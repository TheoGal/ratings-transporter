import json
import threading

import pytest

from fakes import Fake, FakeNavidrome, FakePlex
from transporter import plan, plexlogin, ratingsfile as rf, store
from transporter.apply import apply_rows
from transporter.model import AppError, ConnectError
from transporter.servers import open_server, plex_place
from transporter.store import Server


def song(file, rating=None, **kw):
    name = file[0] if isinstance(file, list) else file
    title = name.replace("\\", "/").split("/")[-1].rsplit(".", 1)[0]
    return {"file": file, "rating": rating, "title": title, "artist": "A", "album": "Al", "track": 1, **kw}


def plex(songs, **kw):
    f = FakePlex(songs, **kw)
    return f, Server("plex", "P", [f.url], "me", "tok", "m1")


def navi(songs, **kw):
    f = FakeNavidrome(songs, **kw)
    return f, Server("navidrome", "N", [f.url], "ted", "pw")


def read(server):
    return open_server(server, "cid").tracks()


def carry(src, sfolder, dst, dfolder, tmp_path, **opt):
    """Extract, save, load and apply, as the window does."""
    path = str(tmp_path / "x.json")
    rf.save(rf.extract(src, read(src), sfolder), path)
    f = rf.load(path)
    rows = plan.build(f.entries, f.server_type, read(dst), dst.type, dfolder, plan.Options(**opt))
    apply_rows(open_server(dst, "cid"), [r for r in rows if r.ticked], lambda r: None, threading.Event())
    return {r.name: r for r in rows}


def ratings(fake):
    return {s["file"].replace("\\", "/").split("/")[-1]: s["rating"] for s in fake.songs.values()}


def test_plex_to_navidrome_is_a_full_reproduction(tmp_path):
    _, p = plex([song("D:\\Music\\Techno\\A\\1.mp3", 8), song("D:\\Music\\Techno\\A\\2.mp3", 7),
                 song("D:\\Music\\Techno\\3.mp3"), song("D:\\Music\\Jazz\\4.mp3", 10)])
    nf, n = navi([song("Techno/A/1.mp3"), song("Techno/A/2.mp3", 1), song("Techno/3.mp3", 5),
                  song("Techno/extra.mp3", 2), song("Jazz/4.mp3")])
    rows = carry(p, ("D:/Music", "Techno"), n, ("Music Library", "Techno"), tmp_path)
    assert {k: r.status for k, r in rows.items()} == {
        "1.mp3": "new", "2.mp3": "change", "3.mp3": "clear", "extra.mp3": "extra"}
    assert ratings(nf) == {"1.mp3": 4, "2.mp3": 4, "3.mp3": 0, "extra.mp3": 2, "4.mp3": None}


def test_navidrome_to_plex_keeps_half_stars_and_clears_with_minus_one(tmp_path):
    _, n = navi([song("T/1.mp3", 4), song("T/2.mp3", 4), song("T/3.mp3")], admin=False)
    pf, p = plex([song("D:\\Music\\T\\1.mp3", 7), song("D:\\Music\\T\\2.mp3", 5), song("D:\\Music\\T\\3.mp3", 2)])
    rows = carry(n, ("Music Library", "T"), p, ("D:/Music", "T"), tmp_path)
    assert rows["1.mp3"].note == "note.half_kept"
    assert ratings(pf) == {"1.mp3": 7, "2.mp3": 8, "3.mp3": None}
    assert ("102", -1.0) in pf.puts


def test_same_kind_of_server_both_ways(tmp_path):
    _, a = plex([song("/data/music/T/1.mp3", 7)], roots=("/data/music",))
    bf, b = plex([song("D:\\Music\\T\\1.mp3")])
    carry(a, ("/data/music", "T"), b, ("D:/Music", "T"), tmp_path)
    assert ratings(bf) == {"1.mp3": 7}
    _, c = navi([song("T/1.mp3", 3)])
    df, d = navi([song("T/1.mp3", 5)])
    carry(c, ("Music Library", "T"), d, ("Music Library", "T"), tmp_path)
    assert ratings(df) == {"1.mp3": 3}


def test_options(tmp_path):
    _, p = plex([song("D:\\Music\\1.mp3", 8), song("D:\\Music\\2.mp3"), song("D:\\Music\\3.mp3", 5)])
    nf, n = navi([song("1.mp3", 2), song("2.mp3", 2), song("3.mp3")])
    rows = carry(p, ("D:/Music",), n, ("Music Library",), tmp_path, overwrite=False, half_up=False)
    assert [rows[k].status for k in ("1.mp3", "2.mp3", "3.mp3")] == ["kept", "kept", "new"]
    assert ratings(nf) == {"1.mp3": 2, "2.mp3": 2, "3.mp3": 2}
    rows = carry(p, ("D:/Music",), n, ("Music Library",), tmp_path, copy_zero=False)
    assert rows["2.mp3"].status == "kept" and ratings(nf) == {"1.mp3": 4, "2.mp3": 2, "3.mp3": 3}


def test_moved_files_match_by_tags_only_when_unique(tmp_path):
    _, p = plex([song("D:\\Music\\old\\x.mp3", 8, title="One", track=1),
                 song("D:\\Music\\old\\y.mp3", 8, title="Two", track=2),
                 song("D:\\Music\\old\\z.mp3", 8, title="Three", track=3, artist="Other"),
                 song("D:\\Music\\old\\w.mp3", 8, title="Four", track=4, duration=100)])
    _, n = navi([song("new/a.mp3", title="One", track=1),
                 song("new/b.mp3", title="Two", track=2), song("new/c.mp3", title="Two", track=2),
                 song("new/d.mp3", title="Three", track=3), song("new/e.mp3", title="Four", track=4)])
    rows = carry(p, ("D:/Music",), n, ("Music Library",), tmp_path)
    assert rows["a.mp3"].note == "note.by_tags" and rows["a.mp3"].status == "new"
    assert rows["y.mp3"].status == "ambiguous"
    assert rows["z.mp3"].status == rows["w.mp3"].status == "not_found"


def test_one_plex_track_with_two_files(tmp_path):
    two = song(["D:\\Music\\a.flac", "D:\\Music\\a.mp3"], 8)
    _, p = plex([two])
    nf, n = navi([song("a.flac"), song("a.mp3")])
    carry(p, ("D:/Music",), n, ("Music Library",), tmp_path)
    assert ratings(nf) == {"a.flac": 4, "a.mp3": 4}
    list(nf.songs.values())[0]["rating"] = 1  # now they disagree: never guess
    rows = carry(n, ("Music Library",), p, ("D:/Music",), tmp_path)
    assert {r.status for r in rows.values()} == {"ambiguous"}


def test_case_and_accents(tmp_path):
    _, p = plex([song("D:\\Music\\Élan\\Über Ångström.mp3", 8), song("D:\\Music\\Café.mp3", 6)])
    nf, n = navi([song("élan/über ångström.mp3"), song("Cafe\u0301.mp3"), song("gone.mp3", 5, missing=True)])
    rows = carry(p, ("D:/Music",), n, ("Music Library",), tmp_path)
    assert sorted(r.status for r in rows.values()) == ["new", "new"]
    two = [song("A.mp3"), song("a.mp3")]
    _, m = navi(two)
    _, q = plex([song("D:\\Music\\a.MP3", 8)])
    assert carry(q, ("D:/Music",), m, ("Music Library",), tmp_path)["a.MP3"].status == "ambiguous"


def test_paging_and_progress():
    _, n = navi([song(f"{i:04}.mp3") for i in range(1203)])
    _, p = plex([song(f"D:\\Music\\{i:04}.mp3") for i in range(1203)])
    for s in (n, p):
        seen = []
        tracks = open_server(s, "cid").tracks(lambda d, t: seen.append((d, t)))
        assert len({t.id for t in tracks}) == 1203 and seen[-1] == (1203, 1203) and len(seen) == 3


def test_undo(tmp_path):
    nf, n = navi([song("1.mp3", 2), song("2.mp3"), song("3.mp3", 5)])
    rows = [plan.Row("change", "1.mp3", "", 2.0, 4.0, "nd0"), plan.Row("new", "2.mp3", "", 0.0, 3.0, "nd1"),
            plan.Row("clear", "3.mp3", "", 5.0, 0.0, "nd2")]
    store.save_backup(n, "x.json", rows)
    apply_rows(open_server(n, "c"), rows, lambda r: None, threading.Event())
    nf.songs["nd2"]["rating"] = 1  # rated again after the load
    (b,) = store.list_backups()
    undo = plan.build_undo(b.tracks, read(n))
    assert {r.name: r.ticked for r in undo} == {"1.mp3": True, "2.mp3": True, "3.mp3": False}
    apply_rows(open_server(n, "c"), [r for r in undo if r.ticked], lambda r: None, threading.Event())
    assert ratings(nf) == {"1.mp3": 2, "2.mp3": 0, "3.mp3": 1}


def test_failures_do_not_stop_the_rest_but_a_dead_server_does():
    pf, p = plex([song(f"D:\\Music\\{i}.mp3") for i in range(9)])
    rows = [plan.Row("new", str(i), "", 0, 4.0, str(100 + i)) for i in range(9)]
    pf.fail.add("101")
    client = open_server(p, "c")
    apply_rows(client, rows, lambda r: None, threading.Event())
    assert [r.result for r in rows] == ["done", "failed"] + ["done"] * 7
    pf.close()
    client.http.session.close()
    with pytest.raises(ConnectError):
        for r in rows:
            r.result = ""
        client.set_rating = lambda *a: (_ for _ in ()).throw(ConnectError("err.connect", url="x"))
        apply_rows(client, rows, lambda r: None, threading.Event())
    assert sum(1 for r in rows if r.result) == 5


def test_wrong_logins_and_wrong_addresses():
    pf, p = plex([song("D:\\Music\\1.mp3")])
    nf, n = navi([])
    for s, key in ((Server("plex", "", [pf.url], "", "bad"), "err.login"),
                   (Server("navidrome", "", [nf.url], "ted", "bad"), "err.login"),
                   (Server("plex", "", ["http://127.0.0.1:9"], "", "tok"), "err.connect"),
                   (Server("plex", "", [pf.url], "", "tok", "another"), "err.other_plex"),
                   (Server("plex", "", ["no address"], "", "tok"), "err.url"),
                   (Server("navidrome", "", [""], "", ""), "err.url")):
        with pytest.raises(AppError) as e:
            open_server(s, "cid").check()
        assert e.value.key == key
    # The first address is dead, the second one works.
    p.urls.insert(0, "http://127.0.0.1:9")
    assert len(read(p)) == 1


def test_files(tmp_path):
    assert rf.default_name(("D:/Music", "Techno")) == "Techno.json"
    assert rf.default_name(("D:/Music",)) == "Music.json"
    assert rf.default_name(("Lib", "AC/DC: Live?")) == "DC_ Live_.json"
    assert rf.default_name(("D:/",)) == "D_.json" or rf.default_name(("D:/",)).endswith(".json")
    assert rf.default_name(("Lib", "CON")) == "ratings CON.json"
    bad = tmp_path / "bad.json"
    for text in ("", "[]", '{"format":"other"}', '{"format":"ratings-transporter","version":1}'):
        bad.write_text(text)
        with pytest.raises(AppError):
            rf.load(str(bad))
    good = {"format": "ratings-transporter", "version": 1, "created": "x", "server": "s", "server_type": "plex",
            "folder": "f", "tracks": [{"path": "a.mp3", "rating": 9}]}
    bad.write_text(json.dumps(good))
    with pytest.raises(AppError):
        rf.load(str(bad))
    good["tracks"][0]["rating"] = 4.5
    bad.write_text(json.dumps(good), encoding="utf-8-sig")
    assert rf.load(str(bad)).entries[0].rating == 4.5


def test_places():
    assert plex_place("D:\\Music\\A\\b.mp3", "M", ["D:\\", "D:\\Music"]).folder == ("D:/Music", "A")
    assert plex_place("/m/A\\B/c.mp3", "M", ["/m"]).folder == ("/m", "A\\B")
    assert plex_place("/else/c.mp3", "M", ["/m"]).folder == ("M", "else")


def test_suggested_folder():
    _, p = plex([song("D:\\Music\\Techno\\A\\1.mp3"), song("D:\\Music\\Techno\\2.mp3")])
    _, n = navi([song("DJ/Techno/A/1.mp3"), song("DJ/Techno/2.mp3"), song("Jazz/2.mp3")])
    e = rf.collect(read(p), ("D:/Music", "Techno"))
    assert plan.suggest_folder(e, read(n)) == ("Music Library", "DJ", "Techno")


def test_servers_are_saved_without_readable_secrets():
    s = Server("navidrome", "N", ["http://x"], "ted", "pässword")
    store.save_servers([s])
    assert "pässword" not in (store.data_dir() / "servers.json").read_text(encoding="utf-8")
    assert store.load_servers() == [s]


def test_plex_sign_in(monkeypatch):
    polls = []

    def handle(method, path, q, h, body):
        assert h["X-Plex-Client-Identifier"] == "cid"
        if path == "/pins" and method == "POST":
            assert q["strong"] == "true"
            return 201, {}, {"id": 7, "code": "abc"}
        if path == "/pins/7":
            polls.append(q["code"])
            return 200, {}, {"id": 7, "authToken": "acc" if len(polls) > 2 else None}
        assert h["X-Plex-Token"] == "acc"
        if path == "/user":
            return 200, {}, {"username": "ted"}
        return 200, {}, [
            {"name": "Phone", "provides": "client,player", "connections": []},
            {"name": "Friend", "provides": "server", "owned": False, "accessToken": "f", "clientIdentifier": "m2",
             "connections": [{"uri": "https://f", "local": False, "relay": False}]},
            {"name": "Home", "provides": "server", "owned": True, "accessToken": "t", "clientIdentifier": "m1",
             "connections": [
                 {"uri": "https://relay", "local": False, "relay": True},
                 {"uri": "https://wan", "local": False, "relay": False},
                 {"uri": "https://lan.plex.direct:32400", "local": True, "relay": False,
                  "address": "192.168.1.10", "port": 32400}]}]

    f = Fake(handle)
    monkeypatch.setattr(plexlogin, "API", f.url)
    opened = []
    user, servers = plexlogin.sign_in("cid", opened.append, threading.Event(), pause=0.01)
    assert user == "ted" and [s.name for s in servers] == ["Home", "Friend"]
    assert servers[0].urls == ["https://lan.plex.direct:32400", "http://192.168.1.10:32400", "https://wan",
                               "https://relay"]
    assert opened[0].startswith("https://app.plex.tv/auth#?clientID=cid&code=abc&context%5Bdevice%5D%5Bproduct%5D=")
