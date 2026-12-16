"""The main window."""

from __future__ import annotations

import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk

from . import APP_NAME, plan, ratingsfile, store, theme
from .apply import apply_rows
from .dialog import ServerDialog
from .i18n import LANGUAGES, error_text, set_language, t
from .model import AppError, Folder, Track, under
from .servers import Cancelled, open_server
from .theme import px

THEME_KEYS = ["light", "dark"]
TABS = ["servers", "extract", "load", "undo"]
TYPE_NAMES = {"plex": "Plex", "navidrome": "Navidrome"}
LEFT_WIDTH = 470
CHECK = "✔"
UNDO = "↩ "  # marks an undo in the list of loads
COLORS = {plan.CLEAR: "error", plan.CHANGE: "info", plan.NEW: "ok"}


def _resource(name: str) -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / name


def stars(rating: float | None) -> str:
    if rating is None:
        return ""
    return f"{rating:g} ★" if rating else "-"


def date_text(iso: str) -> str:
    try:
        return f"{datetime.fromisoformat(iso):%d/%m/%Y %H:%M}"
    except ValueError:
        return iso


@dataclass
class Plan:
    """A preview waiting to be applied."""
    server: store.Server
    rows: list[plan.Row]
    source: str
    filter: str = "all"


@dataclass
class Picker:
    """A server choice with its folder tree. Extract and Load have one each."""
    server_id: str = ""
    tracks: list[Track] | None = None
    folder: Folder | None = None
    combo: ttk.Combobox | None = None
    tree: ttk.Treeview | None = None
    button: ttk.Button | None = None
    nodes: dict[str, Folder] = field(default_factory=dict)


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.s = store.Settings.load()
        self.s.save()  # keeps the id Plex knows this copy by
        set_language(self.s.language)
        self.servers = store.load_servers()
        self.calls: queue.Queue = queue.Queue()
        self.stop = threading.Event()
        self.busy = False
        self.state = ("state.idle", {})
        self.pick = {"extract": Picker(), "load": Picker()}
        self.file: ratingsfile.RatingsFile | None = None
        self.file_name = ""
        self.plans: dict[str, Plan] = {}
        self.backups: list[store.Backup] = []
        self.backup: Path | None = None  # chosen in the Undo tab
        self.filling = None
        self.v_status, self.v_counts, self.v_info, self.v_selected = (tk.StringVar(root) for _ in range(4))
        self.v_file = tk.StringVar(root)
        self.v_overwrite = tk.BooleanVar(root, self.s.overwrite)
        self.v_zero = tk.BooleanVar(root, self.s.copy_zero)

        icon = _resource("assets/icon.ico")
        if sys.platform == "win32" and icon.exists():
            try:
                root.iconbitmap(default=str(icon))
            except tk.TclError:
                pass
        self.palette = theme.apply(root, self.s.theme)
        # The wheel would silently change the server or an option while scrolling over it.
        root.unbind_class("TCombobox", "<MouseWheel>")
        self._build()
        self._fit_window(self.s.geometry)
        self.notebook.select(1 if self.servers else 0)
        root.protocol("WM_DELETE_WINDOW", self._close)
        root.after(50, self._drain)

    # --------------------------------------------------------------- layout

    def _build(self):
        root = self.root
        root.title(APP_NAME)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        top = ttk.Frame(root, padding=px(14, 10, 14, 4))
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        ttk.Label(top, text=APP_NAME, style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(top, text=t("top.theme")).grid(row=0, column=1, padx=px(24, 6))
        self.cb_theme = self._combo(top, [t(f"theme.{k}") for k in THEME_KEYS],
                                    THEME_KEYS.index(self.s.theme) if self.s.theme in THEME_KEYS else 0,
                                    self._switch_theme, 9)
        self.cb_theme.grid(row=0, column=2)
        ttk.Label(top, text=t("top.language")).grid(row=0, column=3, padx=px(16, 6))
        codes = [c for c, _ in LANGUAGES]
        self.cb_lang = self._combo(top, [n for _, n in LANGUAGES],
                                   codes.index(self.s.language) if self.s.language in codes else 0,
                                   self._switch_language, 9)
        self.cb_lang.grid(row=0, column=4)

        body = ttk.Frame(root)
        body.grid(row=1, column=0, sticky="nsew", padx=px(14), pady=px(6))
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self.trees: list[ttk.Treeview] = []
        self.actions: list[ttk.Button] = []  # switched off while something runs
        self.notebook = ttk.Notebook(body, width=px(LEFT_WIDTH))
        for key in TABS:
            f = ttk.Frame(self.notebook, padding=px(14), style="Surface.TFrame")
            getattr(self, f"_{key}_tab")(f)
            self.notebook.add(f, text=t(f"tab.{key}"))
        self.notebook.grid(row=0, column=0, sticky="ns")
        self._results(body).grid(row=0, column=1, sticky="nsew", padx=px(14, 0))

        bottom = ttk.Frame(root, padding=px(14, 4, 14, 10))
        bottom.grid(row=2, column=0, sticky="ew")
        bottom.columnconfigure(0, weight=1)
        self.progress = ttk.Progressbar(bottom, mode="determinate")
        self.progress.grid(row=0, column=0, sticky="ew", padx=px(0, 12))
        self.b_apply = ttk.Button(bottom, text=t("btn.apply"), command=self._apply, style="Accent.TButton")
        self.b_apply.grid(row=0, column=1)
        self.b_stop = ttk.Button(bottom, text=t("btn.stop"), command=self._stop, style="Bar.TButton")
        self.b_stop.grid(row=0, column=2, padx=px(8, 0))
        info = ttk.Frame(bottom)
        info.grid(row=1, column=0, columnspan=3, sticky="ew", pady=px(6, 0))
        ttk.Label(info, textvariable=self.v_counts, style="Status.TLabel").pack(side="right")
        ttk.Label(info, textvariable=self.v_status, style="Status.TLabel").pack(side="left")

        self._colors()
        self._fill_servers()
        self._fill_backups()
        self._show_file()
        self._options()
        self._say()
        self._buttons()
        # Bound last: building the tabs must not count as switching them.
        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self._tab_changed())

    @staticmethod
    def _combo(parent, values, index, on_change, width):
        cb = ttk.Combobox(parent, values=values, state="readonly", width=width)
        if 0 <= index < len(values):
            cb.current(index)
        cb.bind("<<ComboboxSelected>>", lambda e: on_change())
        return cb

    def _tree(self, parent, columns, show="headings", height=3, sideways=False):
        """A table with scrollbars, in a frame. columns: (id, heading key, width, anchor, stretch)."""
        f = ttk.Frame(parent)
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        tree = ttk.Treeview(f, columns=[c[0] for c in columns if c[0] != "#0"], show=show, height=height,
                            selectmode="browse")
        for cid, key, width, anchor, stretch in columns:
            tree.heading(cid, text=t(key) if key else "", anchor="center" if anchor == "center" else "w")
            tree.column(cid, width=px(width), minwidth=px(36), anchor=anchor, stretch=stretch)
        tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(f, orient="vertical", command=tree.yview)
        sb.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=sb.set)
        if sideways:
            hsb = ttk.Scrollbar(f, orient="horizontal", command=tree.xview)
            hsb.grid(row=1, column=0, sticky="ew")
            tree.configure(xscrollcommand=hsb.set)
        tree.bind("<Motion>", lambda e: self._hover(e, tree))
        tree.bind("<Leave>", lambda e: self._hide_tip())
        self.trees.append(tree)
        return f, tree

    def _button(self, parent, key, command, accent=False):
        b = ttk.Button(parent, text=t(key), command=command, style="SurfaceAccent.TButton" if accent else "TButton")
        self.actions.append(b)
        return b

    def _servers_tab(self, f):
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        box, self.stree = self._tree(f, (("name", "col.name", 170, "w", True), ("type", "col.type", 90, "w", False),
                                         ("user", "col.user", 120, "w", False)))
        box.grid(row=0, column=0, sticky="nsew")
        self.stree.bind("<<TreeviewSelect>>", lambda e: self._buttons())
        self.stree.bind("<Double-1>", lambda e: self._edit_server() if self.stree.identify_row(e.y) else None)
        ttk.Label(f, text=t("servers.help"), style="Muted.TLabel", wraplength=px(430), justify="left").grid(
            row=1, column=0, sticky="w", pady=px(8))
        bar = ttk.Frame(f, style="Surface.TFrame")
        bar.grid(row=2, column=0, sticky="w")
        self._button(bar, "servers.add", self._add_server, True).pack(side="left")
        self.b_edit = self._button(bar, "servers.edit", self._edit_server)
        self.b_edit.pack(side="left", padx=px(8))
        self.b_remove = self._button(bar, "servers.remove", self._remove_server)
        self.b_remove.pack(side="left")

    def _picker(self, f, key, row, label, height):
        """Server choice, read button and folder tree."""
        p = self.pick[key]
        line = ttk.Frame(f, style="Surface.TFrame")
        line.grid(row=row, column=0, sticky="ew")
        line.columnconfigure(1, weight=1)
        ttk.Label(line, text=t(label), style="Surface.TLabel").grid(row=0, column=0, padx=px(0, 8))
        p.combo = self._combo(line, [], -1, lambda: self._server_chosen(key), 20)
        p.combo.grid(row=0, column=1, sticky="ew")
        p.button = self._button(line, "pick.read", lambda: self._read(key))
        p.button.grid(row=0, column=2, padx=px(8, 0))
        box, p.tree = self._tree(f, (("#0", "col.folder", 220, "w", True), ("tracks", "col.tracks", 86, "e", False),
                                     ("rated", "col.rated", 90, "e", False)), "tree headings", height)
        p.tree.bind("<<TreeviewSelect>>", lambda e: self._folder_chosen(key))
        return box

    def _extract_tab(self, f):
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)
        self._picker(f, "extract", 0, "pick.server", 3).grid(row=1, column=0, sticky="nsew", pady=px(10, 8))
        ttk.Label(f, textvariable=self.v_selected, style="Muted.TLabel").grid(row=2, column=0, sticky="w")
        self.b_extract = self._button(f, "extract.button", self._extract, True)
        self.b_extract.grid(row=3, column=0, sticky="w", pady=px(8, 0))

    def _scrollable(self, parent) -> ttk.Frame:
        """A frame that fills its place, and scrolls when that is too short for its content."""
        outer = ttk.Frame(parent, style="Surface.TFrame", width=1, height=px(190))
        outer.grid_propagate(False)  # otherwise the hidden scrollbar's place stays empty
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(0, weight=1)
        outer.grid(row=0, column=0, sticky="nsew")
        canvas = self.canvas = tk.Canvas(outer, width=1, height=1, highlightthickness=0, borderwidth=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        inner = ttk.Frame(canvas, style="Surface.TFrame")
        item = canvas.create_window(0, 0, window=inner, anchor="nw")

        def fit(_event=None):
            need, have = inner.winfo_reqheight(), canvas.winfo_height()
            canvas.itemconfigure(item, width=canvas.winfo_width(), height=max(need, have))
            canvas.configure(scrollregion=(0, 0, 1, max(need, have)))
            if need > have > 1:
                bar.grid(row=0, column=1, sticky="ns", padx=px(6, 0))
            else:
                bar.grid_remove()
                canvas.yview_moveto(0)

        def wheel(event):
            # The folder list scrolls by itself.
            if bar.winfo_ismapped() and event.widget is not self.pick["load"].tree:
                canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

        canvas.configure(yscrollincrement=px(40))
        canvas.bind("<Configure>", fit)
        self.fit_load = fit
        outer.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", wheel))
        outer.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
        return inner

    def _load_tab(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(0, weight=1)
        f = self._scrollable(tab)
        f.columnconfigure(0, weight=1)
        f.rowconfigure(4, weight=1)
        line = ttk.Frame(f, style="Surface.TFrame")
        line.grid(row=0, column=0, sticky="ew")
        line.columnconfigure(1, weight=1)
        ttk.Label(line, text=t("load.file"), style="Surface.TLabel").grid(row=0, column=0, padx=px(0, 8))
        ttk.Entry(line, textvariable=self.v_file, state="readonly").grid(row=0, column=1, sticky="ew")
        self._button(line, "load.browse", self._choose_file).grid(row=0, column=2, padx=px(8, 0))
        info = ttk.Label(f, textvariable=self.v_info, style="Muted.TLabel", justify="left", wraplength=px(410))
        info.grid(row=1, column=0, sticky="w", pady=px(6, 8))
        info.bind("<Configure>", self.fit_load)  # a long folder name takes more lines
        tree = self._picker(f, "load", 2, "pick.target", 4)
        ttk.Label(f, text=t("load.folder"), style="Muted.TLabel").grid(row=3, column=0, sticky="w", pady=px(8, 4))
        tree.grid(row=4, column=0, sticky="nsew")

        box = ttk.LabelFrame(f, text=t("load.overwrite"), padding=px(10, 4, 10, 8))
        box.grid(row=5, column=0, sticky="ew", pady=px(8, 0))
        ways = ttk.Frame(box, style="Surface.TFrame")
        ways.pack(anchor="w")
        for value, key in ((True, "load.yes"), (False, "load.no")):
            ttk.Radiobutton(ways, text=t(key), value=value, variable=self.v_overwrite,
                            command=self._options_changed).pack(side="left", padx=px(0, 18))
        self.c_zero = ttk.Checkbutton(box, text=t("load.zero"), variable=self.v_zero, command=self._options_changed)
        self.c_zero.pack(anchor="w")
        half = ttk.Frame(f, style="Surface.TFrame")
        half.grid(row=6, column=0, sticky="ew", pady=px(8, 0))
        half.columnconfigure(1, weight=1)
        ttk.Label(half, text=t("load.half"), style="Surface.TLabel").grid(row=0, column=0, padx=px(0, 8))
        self.cb_half = self._combo(half, [t("half.up"), t("half.down")], 0 if self.s.half_up else 1,
                                   self._options_changed, 24)
        self.cb_half.grid(row=0, column=1, sticky="ew")
        self.b_preview = self._button(tab, "load.preview", self._preview, True)
        self.b_preview.grid(row=1, column=0, sticky="w", pady=px(10, 0))

    def _undo_tab(self, f):
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)
        ttk.Label(f, text=t("undo.help"), style="Muted.TLabel", wraplength=px(430), justify="left").grid(
            row=0, column=0, sticky="w", pady=px(0, 8))
        box, self.utree = self._tree(f, (("date", "col.date", 124, "w", False), ("server", "col.server", 110, "w", True),
                                         ("file", "col.file", 110, "w", True), ("count", "col.count", 66, "e", False)))
        box.grid(row=1, column=0, sticky="nsew")
        self.utree.bind("<<TreeviewSelect>>", lambda e: self._backup_chosen())
        bar = ttk.Frame(f, style="Surface.TFrame")
        bar.grid(row=2, column=0, sticky="w", pady=px(10, 0))
        self.b_undo = self._button(bar, "undo.preview", self._preview_undo, True)
        self.b_undo.pack(side="left")
        ttk.Button(bar, text=t("undo.folder"), command=self._open_backups).pack(side="left", padx=px(8, 0))

    def _results(self, parent):
        f = ttk.Frame(parent)
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)
        self.bar = ttk.Frame(f)
        self.bar.grid(row=0, column=0, sticky="ew", pady=px(0, 6))
        ttk.Label(self.bar, text=t("results.show")).pack(side="left")
        self.cb_filter = self._combo(self.bar, [], -1, self._filter_changed, 17)
        self.cb_filter.pack(side="left", padx=px(6, 12))
        self.b_tick = ttk.Button(self.bar, text=t("btn.tick"), style="Bar.TButton",
                                 command=lambda: self._tick_shown(True))
        self.b_untick = ttk.Button(self.bar, text=t("btn.untick"), style="Bar.TButton",
                                   command=lambda: self._tick_shown(False))
        for b in (self.b_tick, self.b_untick):
            b.pack(side="left", padx=px(0, 8))
        self.box_tracks, self.ttree = self._tree(f, (
            ("track", "col.track", 250, "w", False), ("rating", "col.rating", 70, "w", False),
            ("folder", "col.folder", 200, "w", False), ("artist", "col.artist", 130, "w", False),
            ("album", "col.album", 130, "w", True)), sideways=True)
        self.box_plan, self.ptree = self._tree(f, (
            ("on", "", 36, "center", False), ("track", "col.track", 210, "w", False),
            ("now", "col.now", 56, "w", False), ("after", "col.after", 56, "w", False),
            ("status", "col.status", 100, "w", False), ("folder", "col.folder", 150, "w", False),
            ("note", "col.note", 200, "w", True)), sideways=True)
        self.ptree.bind("<Button-1>", self._click_row)
        self.ptree.bind("<space>", lambda e: self._toggle(self.ptree.selection()))
        for box in (self.box_tracks, self.box_plan):
            box.grid(row=1, column=0, sticky="nsew")
        self.hint = ttk.Label(f, style="Hint.TLabel", justify="center", wraplength=px(420))
        self._tip = None
        self._tip_cell = None
        return f

    # -------------------------------------------------------- looks, language

    def _colors(self):
        p = self.palette
        self.canvas.configure(background=p["surface"])
        ttk.Style(self.root).configure("Hint.TLabel", background=p["field"], foreground=p["muted"])
        for tree in self.trees:
            tree.tag_configure("odd", background=p["stripe"])
        for status in plan.ORDER:
            self.ptree.tag_configure(status, foreground=p[COLORS.get(status, "dim")])
        self.ttree.tag_configure("unrated", foreground=p["dim"])

    def _switch_theme(self):
        self.s.theme = THEME_KEYS[max(0, self.cb_theme.current())]
        self.palette = theme.apply(self.root, self.s.theme)
        self._colors()
        self._save_settings()

    def _switch_language(self):
        code = LANGUAGES[max(0, self.cb_lang.current())][0]
        if code == self.s.language:
            return
        self.s.language = code
        set_language(code)
        tab, progress = self.notebook.index("current"), (self.progress["value"], self.progress["maximum"])
        self._stop_filling()
        for child in self.root.winfo_children():
            child.destroy()
        self._build()
        self._fit_window()
        self.progress.configure(value=progress[0], maximum=progress[1])
        for key in self.pick:
            self._fill_folders(key)
        self.notebook.select(tab)
        self._show_results()
        self._save_settings()

    def _fit_window(self, saved: str | None = None):
        """The minimum size is what the content needs; the window never starts larger than the screen."""
        root = self.root
        root.update_idletasks()
        need = root.winfo_reqheight()
        # The buttons over the preview are hidden at first, but must fit when they appear.
        least = max(px(980), self.notebook.winfo_reqwidth() + self.bar.winfo_reqwidth() + px(42))
        root.minsize(least, need)
        if saved is None:
            if root.winfo_height() < need:
                root.geometry(f"{max(root.winfo_width(), least)}x{need}")
            return
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight() - px(90)  # title bar and taskbar
        m = re.match(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)$", saved)
        w, h = (int(m[1]), int(m[2])) if m else px(1200, 680)
        w, h = min(max(w, least), max(sw - px(16), least)), min(max(h, need), max(sh, need))
        place = f"+{min(max(int(m[3]), 0), max(0, sw - w))}+{min(max(int(m[4]), 0), max(0, sh - h))}" if m else ""
        root.geometry(f"{w}x{h}{place}")

    def _save_settings(self):
        try:
            self.s.save()
        except OSError:
            pass

    # ------------------------------------------------------------- running

    def post(self, call):
        """Runs call() in the window's own thread."""
        self.calls.put(call)

    def _drain(self):
        try:
            for _ in range(200):
                self.calls.get_nowait()()
        except queue.Empty:
            pass
        finally:
            self.root.after(50, self._drain)

    def _run(self, work, done):
        """work(stop) in the background, then done(result) here. One job at a time."""
        if self.busy:
            return
        self.busy = True
        stop = self.stop = threading.Event()
        self.progress.configure(value=0, maximum=1)
        self._buttons()

        def finish(result, error):
            self.busy = False
            self.progress.configure(value=0)
            if isinstance(error, Cancelled):
                self._say("state.stopped")
            elif error:
                self._say("state.error")
            else:
                done(result)
            self._show_results()
            self._buttons()
            if error and not isinstance(error, Cancelled):
                messagebox.showerror(APP_NAME, error_text(error))

        def run():
            try:
                result, error = work(stop), None
            except Exception as e:  # keep the window usable whatever happens
                result, error = None, e
            self.post(lambda: finish(result, error))

        threading.Thread(target=run, daemon=True).start()

    def _stop(self):
        self.stop.set()
        self._say("state.stopping")
        self.b_stop.configure(state="disabled")

    def _say(self, key: str | None = None, **kw):
        if key:
            self.state = (key, kw)
        self.v_status.set(t(self.state[0], **self.state[1]))

    def _progress(self, key, done, total, **kw):
        if self.busy and not self.stop.is_set():
            self.progress.configure(maximum=max(total, 1), value=done)
            self._say(key, done=done, total=total, **kw)

    def _read_tracks(self, server, stop) -> list[Track]:
        """For background jobs."""
        self.post(lambda: self._say("state.connecting", name=server.name))
        return open_server(server, self.s.client_id).tracks(
            lambda d, n: self.post(lambda: self._progress("state.reading", d, n, name=server.name)), stop)

    def _buttons(self):
        """Switches every button on or off to fit what is chosen."""
        for b in self.actions:
            b.configure(state="disabled" if self.busy else "normal")
        for p in self.pick.values():
            p.combo.configure(state="disabled" if self.busy else "readonly")
        self.b_stop.configure(state="normal" if self.busy and not self.stop.is_set() else "disabled")
        if not self.busy:
            def need(button, ok):
                button.configure(state="normal" if ok else "disabled")
            chosen = bool(self.stree.selection())
            need(self.b_edit, chosen)
            need(self.b_remove, chosen)
            for p in self.pick.values():
                need(p.button, p.server_id)
            need(self.b_extract, self.pick["extract"].folder)
            need(self.b_preview, self.file and self.pick["load"].folder)
            need(self.b_undo, self.utree.selection())
        current = self.plans.get(self._tab())
        ticked = sum(r.ticked for r in current.rows) if current else 0
        self.b_apply.configure(state="normal" if ticked and not self.busy else "disabled")
        can = {r.ticked for r in self._shown(current) if self._can_tick(r)} if current and not self.busy else ()
        self.b_tick.configure(state="normal" if False in can else "disabled")
        self.b_untick.configure(state="normal" if True in can else "disabled")
        self.v_counts.set(t("counts.ticked", n=ticked) if current else "")

    def _tab(self) -> str:
        return TABS[self.notebook.index("current")]

    def _tab_changed(self):
        self._show_results()
        self._buttons()

    # ------------------------------------------------------------- servers

    def _server(self, sid: str) -> store.Server | None:
        return next((s for s in self.servers if s.id == sid), None)

    def _fill_servers(self):
        self.stree.delete(*self.stree.get_children())
        for i, s in enumerate(self.servers):
            self.stree.insert("", "end", iid=s.id, values=(s.name, TYPE_NAMES[s.type], s.user),
                              tags=("odd",) if i % 2 else ())
        for p in self.pick.values():
            p.combo.configure(values=[f"{s.name} ({TYPE_NAMES[s.type]})" for s in self.servers])
            ids = [s.id for s in self.servers]
            if p.server_id in ids:
                p.combo.current(ids.index(p.server_id))
            else:
                p.server_id = ""
                p.combo.set("")

    def _add_server(self):
        ServerDialog(self, None, self._server_saved)

    def _edit_server(self):
        sel = self.stree.selection()
        if sel and not self.busy:
            ServerDialog(self, self._server(sel[0]), self._server_saved)

    def _server_saved(self, server):
        old = self._server(server.id)
        if old:
            self.servers[self.servers.index(old)] = server
        else:
            self.servers.append(server)
        self._servers_changed(server.id)
        self.stree.selection_set(server.id)

    def _remove_server(self):
        sel = self.stree.selection()
        if not sel:
            return
        s = self._server(sel[0])
        if messagebox.askyesno(APP_NAME, t("servers.remove_ask", name=s.name)):
            self.servers.remove(s)
            self._servers_changed(s.id)

    def _servers_changed(self, sid: str):
        try:
            store.save_servers(self.servers)
        except OSError as e:
            messagebox.showerror(APP_NAME, t("err.file_write", message=e.strerror or e))
        self._forget(sid)
        self._fill_servers()
        self._buttons()

    def _forget(self, sid: str):
        """What was read from this server no longer counts."""
        for key, p in self.pick.items():
            if p.server_id == sid:
                p.tracks = p.folder = None
                self._fill_folders(key)
        for key in [k for k, v in self.plans.items() if v.server.id == sid]:
            del self.plans[key]
        self._show_results()

    # ------------------------------------------------------------- folders

    def _server_chosen(self, key):
        p = self.pick[key]
        sid = self.servers[p.combo.current()].id
        if sid == p.server_id and p.tracks is not None:
            return
        p.server_id, p.tracks, p.folder = sid, None, None
        self._fill_folders(key)
        if key == "load":
            self.plans.pop("load", None)
            self._options()
        self._show_results()
        self._read(key)

    def _read(self, key):
        p = self.pick[key]
        server = self._server(p.server_id)

        def done(tracks):
            p.tracks = tracks
            if p.folder and not any(under(pl, p.folder) for tr in tracks for pl in tr.places):
                p.folder = None
            if key == "load":
                self.plans.pop("load", None)
                self._suggest()
            self._fill_folders(key)
            self._say("state.read", name=server.name, tracks=len(tracks), rated=sum(1 for x in tracks if x.rating))

        self._run(lambda stop: self._read_tracks(server, stop), done)

    def _fill_folders(self, key):
        p = self.pick[key]
        p.tree.delete(*p.tree.get_children())
        p.nodes.clear()
        total, rated = Counter(), Counter()
        for track in p.tracks or ():
            above = {pl.folder[:n] for pl in track.places for n in range(1, len(pl.folder) + 1)}
            total.update(above)
            if track.rating:
                rated.update(above)
        ids = {(): ""}
        for folder in sorted(total, key=lambda f: [x.casefold() for x in f]):
            iid = p.tree.insert(ids[folder[:-1]], "end", text=folder[-1], open=len(folder) == 1 and len(total) < 5000,
                                values=(total[folder], rated[folder] or ""))
            ids[folder] = iid
            p.nodes[iid] = folder
        if p.folder in ids:
            p.tree.selection_set(ids[p.folder])
            p.tree.see(ids[p.folder])
        self._show_selected()

    def _folder_chosen(self, key):
        p = self.pick[key]
        sel = p.tree.selection()
        folder = p.nodes.get(sel[0]) if sel else None
        if folder == p.folder:
            return
        p.folder = folder
        if key == "load":
            self.plans.pop("load", None)
        self._show_selected()
        self._show_results()
        self._buttons()

    def _show_selected(self):
        p = self.pick["extract"]
        if p.tracks is None or not p.folder:
            self.v_selected.set(t("extract.none"))
            return
        inside = [x for x in p.tracks if any(under(pl, p.folder) for pl in x.places)]
        self.v_selected.set(t("extract.selected", tracks=len(inside), rated=sum(1 for x in inside if x.rating)))

    def _suggest(self):
        p = self.pick["load"]
        if self.file and p.tracks and not p.folder:
            p.folder = plan.suggest_folder(self.file.entries, p.tracks)

    # ------------------------------------------------------------- extract

    def _extract(self):
        p = self.pick["extract"]
        server = self._server(p.server_id)
        path = filedialog.asksaveasfilename(
            title=t("extract.button"), initialdir=self.s.file_dir or None, defaultextension=".json",
            initialfile=ratingsfile.default_name(p.folder), filetypes=[(t("type.files"), "*.json")])
        if not path:
            return
        self._remember_dir(path)
        folder = p.folder

        def work(stop):
            # Read again, so the file has the ratings of this moment.
            tracks = self._read_tracks(server, stop)
            rf = ratingsfile.extract(server, tracks, folder)
            try:
                ratingsfile.save(rf, path)
            except OSError as e:
                raise AppError("err.file_write", message=e.strerror or str(e)) from None
            return tracks, rf

        def done(result):
            p.tracks, rf = result
            self._fill_folders("extract")
            self._open_file(path)  # ready in the Load tab
            self._say("state.saved", tracks=len(rf.entries), rated=rf.rated, file=os.path.normpath(path))

        self._run(work, done)

    def _remember_dir(self, path):
        self.s.file_dir = os.path.dirname(path)
        self._save_settings()

    # ---------------------------------------------------------------- load

    def _choose_file(self):
        path = filedialog.askopenfilename(title=t("load.file"), initialdir=self.s.file_dir or None,
                                          filetypes=[(t("type.files"), "*.json")])
        if path:
            self._remember_dir(path)
            self._open_file(path)

    def _open_file(self, path):
        try:
            self.file = ratingsfile.load(path)
        except AppError as e:
            messagebox.showerror(APP_NAME, error_text(e))
            return
        self.file_name = os.path.basename(path)
        self.v_file.set(os.path.normpath(path))
        self.plans.pop("load", None)
        self.pick["load"].folder = None
        self._suggest()
        self._fill_folders("load")
        self._show_file()
        self._options()
        self._show_results()
        self._buttons()

    def _show_file(self):
        f = self.file
        self.v_info.set(t("load.info", folder=f.folder, server=f"{f.server} ({TYPE_NAMES.get(f.server_type, '?')})",
                          date=date_text(f.created), tracks=len(f.entries), rated=f.rated) if f else t("load.nofile"))

    def _options(self):
        """Greys out what has no effect."""
        self.c_zero.configure(state="normal" if self.v_overwrite.get() else "disabled")
        target = self._server(self.pick["load"].server_id)
        kinds = {self.file.server_type if self.file else "", target.type if target else ""}
        self.cb_half.configure(state="readonly" if "navidrome" in kinds or "" in kinds else "disabled")

    def _options_changed(self):
        self.s.overwrite, self.s.copy_zero = self.v_overwrite.get(), self.v_zero.get()
        self.s.half_up = self.cb_half.current() != 1
        self._save_settings()
        self._options()
        if self.plans.pop("load", None):
            self._show_results()
            self._buttons()

    def _preview(self):
        p, f = self.pick["load"], self.file
        server, folder = self._server(p.server_id), p.folder
        opt = plan.Options(self.s.overwrite, self.s.copy_zero, self.s.half_up)

        def work(stop):
            tracks = self._read_tracks(server, stop)
            return tracks, plan.build(f.entries, f.server_type, tracks, server.type, folder, opt)

        def done(result):
            p.tracks, rows = result
            self._fill_folders("load")
            self._set_plan("load", Plan(server, rows, self.file_name))

        self._run(work, done)

    def _set_plan(self, key, new):
        self.plans[key] = new
        changes = any(r.status in plan.CHANGES for r in new.rows)
        self._say("state.preview" if changes else "state.nothing")

    # ---------------------------------------------------------------- undo

    def _fill_backups(self):
        self.backups = store.list_backups()
        self.utree.delete(*self.utree.get_children())
        for i, b in enumerate(self.backups):
            self.utree.insert("", "end", iid=str(i), tags=("odd",) if i % 2 else (),
                              values=(date_text(b.created), b.server_name, b.source, len(b.tracks)))
            if b.path == self.backup:
                self.utree.selection_set(str(i))

    def _backup_chosen(self):
        sel = self.utree.selection()
        path = self.backups[int(sel[0])].path if sel else None
        if path == self.backup:
            return
        self.backup = path
        if self.plans.pop("undo", None):
            self._show_results()
        self._buttons()

    def _preview_undo(self):
        b = self.backups[int(self.utree.selection()[0])]
        server = self._server(b.server_id)
        if not server or server.user != b.user:
            messagebox.showerror(APP_NAME, t("err.undo_server", name=b.server_name))
            return
        self._run(lambda stop: plan.build_undo(b.tracks, self._read_tracks(server, stop)),
                  lambda rows: self._set_plan("undo", Plan(server, rows, UNDO + b.source.removeprefix(UNDO))))

    def _open_backups(self):
        path = str(store.backups_dir())
        try:
            if sys.platform == "win32":
                os.startfile(path)
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])
        except OSError:
            pass

    # --------------------------------------------------------------- apply

    def _apply(self):
        key = self._tab()
        current = self.plans[key]
        rows = [r for r in current.rows if r.ticked]
        n = Counter(r.status for r in rows)
        text = t("apply.ask_undo", n=len(rows), server=current.server.name) if key == "undo" else t(
            "apply.ask", n=len(rows), server=current.server.name, **{k: n[k] for k in plan.CHANGES})
        if not messagebox.askyesno(APP_NAME, text):
            return
        counter = iter(range(1, len(rows) + 1))

        def changed(row):
            done = next(counter)
            self.post(lambda: (self._row_done(current, row), self._progress("state.applying", done, len(rows))))

        def work(stop):
            try:
                store.save_backup(current.server, current.source, rows)
            except OSError as e:
                raise AppError("err.file_write", message=e.strerror or str(e)) from None
            error = None
            try:
                apply_rows(open_server(current.server, self.s.client_id), rows, changed, stop)
            except AppError as e:
                error = e
            return stop.is_set(), error

        def done(result):
            stopped, error = result
            failed = sum(r.result == "failed" for r in rows)
            good = sum(r.result == "done" for r in rows)
            # Folder counts and the other tab's preview are out of date now.
            for p in self.pick.values():
                if p.server_id == current.server.id and p.tracks:
                    new = {r.track_id: r.new for r in rows if r.result == "done"}
                    for track in p.tracks:
                        track.rating = new.get(track.id, track.rating)
            for k in self.pick:
                self._fill_folders(k)
            for k in [k for k, v in self.plans.items() if k != key and v.server.id == current.server.id]:
                del self.plans[k]
            self._fill_backups()
            if error or failed:
                self._say("state.applied_failed", done=good, failed=failed)
            elif stopped:
                self._say("state.stopped")
            else:
                self._say("state.applied", done=good, name=current.server.name)
            if error:
                self.root.after_idle(lambda: messagebox.showerror(APP_NAME, error_text(error)))

        self._run(work, done)

    def _row_done(self, current, row):
        if row.result == "done":
            row.ticked = False
        if self.plans.get(self._tab()) is current:
            iid = str(row.index)
            if self.ptree.exists(iid):
                self.ptree.item(iid, values=self._plan_values(row))

    # ------------------------------------------------------------- results

    def _show_results(self):
        """Puts what belongs to the current tab on the right."""
        tab = self._tab()
        self._hide_tip()
        self._stop_filling()
        current = self.plans.get(tab)
        empty = True
        if tab in ("load", "undo"):
            self.box_tracks.grid_remove()  # not just covered, or it is drawn too
            self.box_plan.grid()
            if current:
                self.bar.grid()
                self._fill_plan(current)
                empty = False
            else:
                self.bar.grid_remove()
                self.ptree.delete(*self.ptree.get_children())
        else:
            self.box_plan.grid_remove()
            self.box_tracks.grid()
            self.bar.grid_remove()
            p = self.pick["extract"]
            self.ttree.delete(*self.ttree.get_children())
            if tab == "extract" and p.tracks is not None and p.folder:
                self._fill_tracks(p)
                empty = False
        if empty:
            self.hint.configure(text=t(f"hint.{tab}"))
            self.hint.place(relx=0.5, rely=0.45, anchor="center")
            self.hint.lift()
        else:
            self.hint.place_forget()

    def _fill(self, tree, items):
        """Adds rows in small portions, so that large libraries do not freeze the window."""
        tree.delete(*tree.get_children())
        tree.yview_moveto(0)
        source = enumerate(items)

        def more():
            self.filling = None
            for _ in range(400):
                try:
                    i, (iid, values, tag) = next(source)
                except StopIteration:
                    return
                tree.insert("", "end", iid=iid, values=values, tags=(tag, "odd") if i % 2 else (tag,))
            self.filling = self.root.after(1, more)

        more()

    def _stop_filling(self):
        if self.filling:
            self.root.after_cancel(self.filling)
            self.filling = None

    def _fill_tracks(self, p):
        rows = []
        for track in p.tracks:
            for place in track.places:
                rel = under(place, p.folder)
                if rel:
                    rows.append(("/".join(rel[:-1]), rel[-1], track))
        rows.sort(key=lambda r: (r[0].casefold(), r[1].casefold()))
        self._fill(self.ttree, ((str(i), (name, stars(x.rating), folder, x.artist, x.album),
                                 "rated" if x.rating else "unrated") for i, (folder, name, x) in enumerate(rows)))

    def _fill_plan(self, current: Plan):
        n = Counter(r.status for r in current.rows)
        self.filters = ["all"] + [s for s in plan.ORDER if n[s]]
        if current.filter not in self.filters:
            current.filter = "all"
        self.cb_filter.configure(values=[f"{t('filter.all')} ({len(current.rows)})"] +
                                        [f"{t(f'status.{s}')} ({n[s]})" for s in self.filters[1:]])
        self.cb_filter.current(self.filters.index(current.filter))
        for i, r in enumerate(current.rows):
            r.index = i
        self._fill(self.ptree, [(str(r.index), self._plan_values(r), r.status) for r in self._shown(current)])

    @staticmethod
    def _shown(current: Plan):
        return [r for r in current.rows if current.filter in ("all", r.status)]

    @staticmethod
    def _plan_values(r):
        status = t(f"status.{r.status}")
        if r.result:
            status = t(f"result.{r.result}")
        note = error_text(r.error) if r.error else t(r.note) if r.note else ""
        mark = CHECK if r.ticked else ""
        return mark, r.name, stars(r.old), stars(r.new), status, r.folder, note

    def _filter_changed(self):
        current = self.plans[self._tab()]
        current.filter = self.filters[max(0, self.cb_filter.current())]
        self._stop_filling()
        self._fill_plan(current)
        self._buttons()

    def _can_tick(self, r) -> bool:
        return r.status in plan.CHANGES and r.result != "done"

    def _tick_shown(self, on: bool):
        current = self.plans.get(self._tab())
        if not current or self.busy:
            return
        for r in self._shown(current):
            if self._can_tick(r):
                r.ticked = on
                if self.ptree.exists(str(r.index)):
                    self.ptree.set(str(r.index), "on", CHECK if on else "")
        self._buttons()

    def _toggle(self, iids):
        current = self.plans.get(self._tab())
        if not current or self.busy:
            return
        for iid in iids:
            r = current.rows[int(iid)]
            if self._can_tick(r):
                r.ticked = not r.ticked
                self.ptree.set(iid, "on", CHECK if r.ticked else "")
        self._buttons()

    def _click_row(self, event):
        if self.ptree.identify_region(event.x, event.y) == "cell" and self.ptree.identify_column(event.x) == "#1":
            self._toggle([self.ptree.identify_row(event.y)])

    def _hover(self, event, tree):
        """Shows the whole text of a cell that does not fit its column."""
        row, col = tree.identify_row(event.y), tree.identify_column(event.x)
        if (tree, row, col) == self._tip_cell:
            return
        self._hide_tip()
        self._tip_cell = (tree, row, col)
        if not row or not col or col == "#0":
            return
        text = str(tree.set(row, col))
        if not text or tkfont.nametofont("TkDefaultFont").measure(text) <= tree.column(col, "width") - px(8):
            return
        tip = self._tip = tk.Toplevel(self.root)
        tip.wm_overrideredirect(True)
        tk.Label(tip, text=text, justify="left", wraplength=px(560), padx=px(8), pady=px(4),
                 background=self.palette["surface"], foreground=self.palette["text"], highlightthickness=1,
                 highlightbackground=self.palette["border_strong"], font="TkDefaultFont").pack()
        tip.update_idletasks()
        right = self.root.winfo_rootx() + self.root.winfo_width()
        x = max(self.root.winfo_rootx(), min(event.x_root + px(14), right - tip.winfo_reqwidth() - px(4)))
        tip.wm_geometry(f"+{x}+{event.y_root + px(18)}")

    def _hide_tip(self):
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None
        self._tip_cell = None

    def _close(self):
        self.stop.set()
        self.s.geometry = self.root.geometry() if self.root.state() == "normal" else self.s.geometry
        self._save_settings()
        self.root.destroy()


def main() -> int:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0
