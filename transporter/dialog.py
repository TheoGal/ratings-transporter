"""The add / edit server window."""

from __future__ import annotations

import threading
import tkinter as tk
import webbrowser
from dataclasses import replace
from tkinter import messagebox, ttk

from . import APP_NAME, plexlogin
from .servers import Cancelled, Plex, open_server
from .store import Server
from .texts import error_text, t
from .theme import px

TYPES = [("plex", "Plex"), ("navidrome", "Navidrome")]


class ServerDialog:
    """Calls on_save(server) after a successful test, or when the user insists."""

    def __init__(self, app, server: Server | None, on_save):
        self.app, self.on_save = app, on_save
        self.old = server
        self.base = server or Server("plex")
        self.found: list[plexlogin.PlexServer] = []
        self.stop = threading.Event()
        self.busy = False

        w = self.win = tk.Toplevel(app.root)
        w.withdraw()
        w.title(t("dlg.edit" if server else "dlg.add"))
        w.configure(background=app.palette["surface"])
        w.transient(app.root)
        w.resizable(False, False)
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<Escape>", lambda e: self.close())
        w.bind("<Return>", lambda e: self._save())

        s = self.base
        self.v_type = tk.StringVar(w, s.type)
        self.v_name = tk.StringVar(w, s.name)
        self.v_url = tk.StringVar(w, s.url)
        self.v_user = tk.StringVar(w, s.user)
        self.v_secret = tk.StringVar(w, s.secret)
        self.v_insecure = tk.BooleanVar(w, s.insecure)
        self.v_status = tk.StringVar(w)

        f = self.frame = ttk.Frame(w, padding=px(18), style="Surface.TFrame")
        f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)
        kinds = ttk.Frame(f, style="Surface.TFrame")
        self._label(0, "dlg.type")
        kinds.grid(row=0, column=1, sticky="w", pady=px(4))
        for key, name in TYPES:
            ttk.Radiobutton(kinds, text=name, value=key, variable=self.v_type, command=self._fields,
                            state="disabled" if server else "normal").pack(side="left", padx=px(0, 18))
        self.body = ttk.Frame(f, style="Surface.TFrame")
        self.body.grid(row=1, column=0, columnspan=2, sticky="ew")
        self._label(2, "dlg.name")
        self.e_name = ttk.Entry(f, textvariable=self.v_name, width=46)
        self.e_name.grid(row=2, column=1, sticky="ew", pady=px(4))
        ttk.Checkbutton(f, text=t("dlg.insecure"), variable=self.v_insecure).grid(
            row=3, column=1, sticky="w", pady=px(4))
        self.l_status = ttk.Label(f, textvariable=self.v_status, style="Muted.TLabel", wraplength=px(430),
                                  justify="left")
        self.l_status.grid(row=4, column=0, columnspan=2, sticky="w", pady=px(8, 4))
        buttons = ttk.Frame(f, style="Surface.TFrame")
        buttons.grid(row=5, column=0, columnspan=2, sticky="e", pady=px(8, 0))
        self.b_save = ttk.Button(buttons, text=t("dlg.save"), command=self._save, style="SurfaceAccent.TButton")
        self.b_save.pack(side="left", padx=px(0, 8))
        ttk.Button(buttons, text=t("dlg.cancel"), command=self.close).pack(side="left")

        self._fields()
        w.update_idletasks()
        r = app.root
        x = r.winfo_rootx() + (r.winfo_width() - w.winfo_reqwidth()) // 2
        y = r.winfo_rooty() + max(0, (r.winfo_height() - w.winfo_reqheight()) // 3)
        w.geometry(f"+{max(0, x)}+{max(0, y)}")
        w.deiconify()
        w.grab_set()
        w.focus_set()

    def _label(self, row, key, parent=None):
        ttk.Label(parent or self.frame, text=t(key), style="Surface.TLabel", width=11).grid(
            row=row, column=0, sticky="w", padx=px(0, 10), pady=px(4))

    def _fields(self):
        """The fields of the chosen server type."""
        b = self.body
        for child in b.winfo_children():
            child.destroy()
        b.columnconfigure(1, weight=1)

        def entry(row, key, var, show=""):
            self._label(row, key, b)
            ttk.Entry(b, textvariable=var, width=46, show=show).grid(row=row, column=1, sticky="ew", pady=px(4))

        if self.v_type.get() == "plex":
            self.b_signin = ttk.Button(b, text=t("dlg.signin"), command=self._sign_in, style="SurfaceAccent.TButton")
            self.b_signin.grid(row=0, column=1, sticky="w", pady=px(8, 6))
            self._label(1, "dlg.server", b)
            self.cb_found = ttk.Combobox(b, state="disabled")
            self.cb_found.grid(row=1, column=1, sticky="ew", pady=px(4))
            self.cb_found.bind("<<ComboboxSelected>>", lambda e: self._choose())
            ttk.Label(b, text=t("dlg.signin_help"), style="Muted.TLabel").grid(
                row=2, column=1, sticky="w", pady=px(8, 2))
            entry(3, "dlg.url", self.v_url)
            entry(4, "dlg.token", self.v_secret, "•")
        else:
            entry(0, "dlg.url", self.v_url)
            entry(1, "dlg.user", self.v_user)
            entry(2, "dlg.password", self.v_secret, "•")

    def _say(self, text, error=False):
        self.v_status.set(text)
        self.l_status.configure(style="Error.TLabel" if error else "Muted.TLabel")

    def _run(self, work, done):
        """work() in the background, then done(result, error) here if the window is still open."""
        self.busy = True
        self.b_save.configure(state="disabled")

        def finish(result, error):
            if not self.win.winfo_exists():
                return
            self.busy = False
            self.b_save.configure(state="normal")
            done(result, error)

        def run():
            try:
                result, error = work(), None
            except Exception as e:
                result, error = None, e
            self.app.post(lambda: finish(result, error))

        threading.Thread(target=run, daemon=True).start()

    # -------------------------------------------------------------- Plex

    def _sign_in(self):
        self._say(t("dlg.waiting"))
        self.b_signin.configure(state="disabled")
        self.stop.set()
        stop = self.stop = threading.Event()

        def done(result, error):
            if self.v_type.get() != "plex":
                return
            self.b_signin.configure(state="normal")
            if error:
                if not isinstance(error, Cancelled):
                    self._say(error_text(error), True)
                return
            user, self.found = result
            if not self.found:
                self._say(t("dlg.no_servers"), True)
                return
            self.v_user.set(user)
            self.cb_found.configure(state="readonly", values=[s.name for s in self.found])
            self._say(t("dlg.signed", user=user))
            self.win.lift()
            current = [i for i, s in enumerate(self.found) if s.machine_id == self.base.machine_id]
            if current or len(self.found) == 1:
                self.cb_found.current(current[0] if current else 0)
                self._choose()

        client = self.app.s.client_id
        self._run(lambda: plexlogin.sign_in(client, webbrowser.open, stop), done)

    def _choose(self):
        i = self.cb_found.current()
        if i < 0 or self.busy:
            return
        p = self.found[i]
        self.base = replace(self.base, type="plex", urls=p.urls, secret=p.token, machine_id=p.machine_id)
        self.v_secret.set(p.token)
        if not self.old or not self.v_name.get():
            self.v_name.set(p.name)
        self.v_url.set(p.urls[0] if p.urls else "")
        self._say(t("dlg.finding"))
        probe = Plex(replace(self.base, insecure=self.v_insecure.get()), self.app.s.client_id)
        self.cb_found.configure(state="disabled")

        def done(_result, error):
            if self.v_type.get() != "plex":
                return
            self.cb_found.configure(state="readonly")
            if error:
                self._say(t("dlg.no_address"), True)
                return
            self.v_url.set(probe.url)
            self._say("")

        self._run(probe.connect, done)

    # -------------------------------------------------------------- save

    def _server(self) -> Server | None:
        url = self.v_url.get().strip().rstrip("/")
        kind, user, secret = self.v_type.get(), self.v_user.get().strip(), self.v_secret.get()
        if kind == "plex":
            secret = secret.strip()
        if not url or not secret or (kind == "navidrome" and not user):
            return None
        if "://" not in url:
            url = "http://" + url
        urls, machine = [url], ""
        if kind == "plex":
            if url in self.base.urls:  # still the server chosen from the list: keep its other addresses
                urls += [u for u in self.base.urls if u != url]
                machine = self.base.machine_id
            if secret != self.base.secret:
                user = ""  # another token can be another user
        name = self.v_name.get().strip() or dict(TYPES)[kind]
        return replace(self.base, type=kind, name=name, urls=urls, user=user, secret=secret, machine_id=machine,
                       insecure=self.v_insecure.get())

    def _save(self):
        if self.busy:
            return
        server = self._server()
        if server is None:
            self._say(t("dlg.missing"), True)
            return
        client = open_server(server, self.app.s.client_id)
        self._say(t("dlg.testing"))

        def done(_result, error):
            if error:
                text = error_text(error)
                self._say(text, True)
                if not messagebox.askyesno(APP_NAME, t("dlg.save_anyway", error=text), parent=self.win,
                                           default="no", icon="warning"):
                    return
            elif server.type == "plex":
                server.machine_id = client.machine_id
            self.close()
            self.on_save(server)

        self._run(client.check, done)

    def close(self):
        self.stop.set()
        self.win.grab_release()
        self.win.destroy()
