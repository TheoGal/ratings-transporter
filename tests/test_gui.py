"""Drives the real window against the local servers. Skipped where there is no screen."""

import gc
import sys
import threading
import time
import tkinter as tk

import pytest

from fakes import FakeNavidrome, FakePlex
from test_transporter import ratings, song
from transporter import dialog, gui, plexlogin, store, theme
from transporter.store import Server


# Tk must be cleaned up by the thread that made it. The app has one window until it exits, but these
# tests open several, so closed ones are kept and garbage is only collected here, not in other threads.
ROOTS = []


def open_root():
    for attempt in range(5):
        try:
            return tk.Tk()
        except tk.TclError as e:
            error = e
            if sys.platform != "win32":
                pytest.skip("no screen")
            time.sleep(0.5)  # Windows sometimes fails to read Tcl's own files at once
    raise error


class Window:
    def __init__(self, monkeypatch, servers):
        self.root = open_root()
        ROOTS.append(self.root)
        self.errors, self.asked, self.shown = [], [], []
        self.root.report_callback_exception = lambda *a: self.errors.append(a)
        monkeypatch.setattr(gui.messagebox, "askyesno", lambda *a, **k: (self.asked.append(a[1]), True)[1])
        monkeypatch.setattr(gui.messagebox, "showerror", lambda *a, **k: self.shown.append(a[1]))
        store.save_servers(servers)
        self.app = gui.App(self.root)
        self.wait()

    def wait(self, until=lambda: True, limit=30):
        end, settle = time.time() + limit, time.time() + 0.15
        while time.time() < settle or self.app.busy or self.app.filling or not until():
            assert time.time() < end, "the window did not finish"
            self.root.update()
            time.sleep(0.005)

    def choose(self, key, index, folder):
        p = self.app.pick[key]
        p.combo.current(index)
        self.app._server_chosen(key)
        self.wait()
        if folder:
            p.tree.selection_set(next(k for k, v in p.nodes.items() if v == folder))
            self.wait()

    def close(self):
        self.app._close()
        theme._IMAGES.clear()  # they belong to the closed window
        assert not self.errors, self.errors


@pytest.fixture
def window(monkeypatch):
    opened = []
    gc.collect()
    gc.disable()

    def make(servers):
        opened.append(Window(monkeypatch, servers))
        return opened[-1]

    yield make
    try:
        for w in opened:
            w.close()
    finally:
        gc.collect()
        gc.enable()


def on(button):
    return str(button["state"]) == "normal"


def test_extract_load_retry_undo(window, monkeypatch, tmp_path):
    pf = FakePlex([song("D:\\Music\\T\\1.mp3", 7), song("D:\\Music\\T\\2.mp3"), song("D:\\Music\\T\\3.mp3", 2)])
    nf = FakeNavidrome([song("T/1.mp3", 1), song("T/2.mp3", 5), song("T/3.mp3")])
    w = window([Server("plex", "P", [pf.url], "", "tok"), Server("navidrome", "N", [nf.url], "ted", "pw")])
    app, path = w.app, str(tmp_path / "T.json")
    w.choose("extract", 1, ("Music Library", "T"))
    monkeypatch.setattr(gui.filedialog, "asksaveasfilename", lambda **k: path)
    app._extract()
    w.wait()
    app.notebook.select(2)
    assert app.file_name == "T.json" and len(app.file.entries) == 3  # opened by the extraction
    w.choose("load", 0, None)
    assert app.pick["load"].folder == ("D:/Music", "T")  # found by itself
    assert on(app.b_preview) and not on(app.b_apply)
    app._preview()
    w.wait()
    assert not pf.puts and on(app.b_apply)
    assert on(app.b_untick) and not on(app.b_tick)
    app._tick_shown(False)
    assert on(app.b_tick) and not on(app.b_untick) and not on(app.b_apply)
    app._tick_shown(True)
    app.cb_filter.current(app.filters.index("clear"))
    app._filter_changed()
    app._tick_shown(False)
    assert on(app.b_tick) and not on(app.b_untick) and on(app.b_apply)  # the other rows are still ticked
    app._tick_shown(True)
    app._options_changed()  # an old preview must not be applicable
    assert not on(app.b_apply)
    app._preview()
    w.wait()
    pf.fail.add("101")
    app._apply()
    w.wait()
    assert ratings(pf) == {"1.mp3": 2, "2.mp3": None, "3.mp3": None} and on(app.b_apply)
    pf.fail.clear()
    app._apply()
    w.wait()
    assert ratings(pf) == {"1.mp3": 2, "2.mp3": 10, "3.mp3": None} and not on(app.b_apply)
    assert not on(app.b_tick) and not on(app.b_untick)
    assert len(w.asked) == 2 and not w.shown

    app.notebook.select(3)
    for row in ("0", "2"):  # newest first; the first undo adds a line of its own
        w.wait()
        app.utree.selection_set(row)
        w.wait()
        app._preview_undo()
        w.wait()
        if on(app.b_apply):
            app._apply()
            w.wait()
        app.utree.selection_set([])
        w.wait()
    assert ratings(pf) == {"1.mp3": 7, "2.mp3": None, "3.mp3": 2}


def test_errors_are_shown_and_the_window_stays_usable(window):
    nf = FakeNavidrome([song("1.mp3")])
    w = window([Server("navidrome", "bad", [nf.url], "ted", "wrong"), Server("navidrome", "ok", [nf.url], "ted", "pw")])
    w.choose("extract", 0, None)
    assert len(w.shown) == 1
    w.choose("extract", 1, ("Music Library",))
    assert on(w.app.b_extract)


def test_add_plex_by_signing_in(window, monkeypatch):
    pf = FakePlex([song("D:\\Music\\1.mp3")])
    go = threading.Event()

    def sign_in(client, browser, stop):
        go.wait(5)
        return "ted", [plexlogin.PlexServer("Home", "tok", "m1", True, ["http://127.0.0.1:9", pf.url])]

    monkeypatch.setattr(plexlogin, "sign_in", sign_in)
    w = window([])
    d = dialog.ServerDialog(w.app, None, w.app._server_saved)
    d._sign_in()
    go.set()
    w.wait(lambda: d.v_url.get() == pf.url and not d.busy)
    assert d.v_name.get() == "Home"
    d._save()
    w.wait(lambda: not d.win.winfo_exists())
    (s,) = store.load_servers()
    assert (s.name, s.user, s.urls, s.machine_id) == ("Home", "ted", [pf.url, "http://127.0.0.1:9"], "m1")
    assert s.secret == "tok"


def test_themes(window):
    nf = FakeNavidrome([song("T/1.mp3", 3)])
    w = window([Server("navidrome", "N", [nf.url], "ted", "pw")])
    w.choose("extract", 0, ("Music Library", "T"))
    for i in (1, 0):
        w.app.cb_theme.current(i)
        w.app._switch_theme()
        w.wait()
        assert w.app.pick["extract"].folder == ("Music Library", "T") and len(w.app.ttree.get_children()) == 1


def test_short_window(window):
    nf = FakeNavidrome([song("T/1.mp3", 3)])
    w = window([Server("navidrome", "N", [nf.url], "ted", "pw")])
    app = w.app
    app.notebook.select(2)
    width, least = w.root.minsize()
    tree = app.pick["load"].tree
    for height, scrolls in ((theme.px(700), False), (least, True), (theme.px(700), False)):
        w.root.geometry(f"{width}x{height}")
        w.wait(lambda: w.root.winfo_height() == height)
        w.wait()
        assert (app.canvas.yview() != (0.0, 1.0)) == scrolls
        assert app.b_preview.winfo_rooty() + app.b_preview.winfo_height() < app.b_apply.winfo_rooty()
        assert (app.canvas.winfo_width() == app.canvas.master.winfo_width()) != scrolls
        assert tree.master.winfo_width() == app.canvas.winfo_width()


def test_folders_start_closed_and_stay_as_left(window, monkeypatch, tmp_path):
    nf = FakeNavidrome([song(f"{g}/{a}/{i}.mp3") for g in "ABC" for a in "xyz" for i in range(3)])
    w = window([Server("navidrome", "N", [nf.url], "ted", "pw"), Server("navidrome", "M", [nf.url], "ted", "pw")])
    app, p = w.app, w.app.pick["extract"]
    w.choose("extract", 0, None)
    tree = p.tree

    def opened():
        return {f for iid, f in p.nodes.items() if tree.item(iid, "open")}

    assert opened() == set()
    iid = {f: i for i, f in p.nodes.items()}
    for f in (("Music Library",), ("Music Library", "B")):
        tree.item(iid[f], open=True)
    tree.selection_set(iid[("Music Library", "B", "y")])
    w.wait()
    monkeypatch.setattr(gui.filedialog, "asksaveasfilename", lambda **k: str(tmp_path / "y.json"))
    app._extract()
    w.wait()
    assert opened() == {("Music Library",), ("Music Library", "B")}
    assert p.folder == ("Music Library", "B", "y")
    w.choose("extract", 1, None)  # another server starts closed again
    assert opened() == set()
