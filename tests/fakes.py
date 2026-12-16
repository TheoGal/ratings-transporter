"""Local servers that answer like Plex and Navidrome do, for the requests the app makes."""

from __future__ import annotations

import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit


class Fake:
    def __init__(self, handler):
        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            disable_nagle_algorithm = True

            def log_message(self, *a):
                pass

            def _go(self):
                u = urlsplit(self.path)
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n)) if n else None
                status, headers, data = handler(self.command, u.path, q, self.headers, body)
                raw = b"" if data is None else json.dumps(data).encode()
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            do_GET = do_POST = do_PUT = _go

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.srv.server_port}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


class FakePlex(Fake):
    """songs: list of dicts with file, rating (Plex 0-10 or None) and tags."""

    def __init__(self, songs, roots=("D:\\Music",), token="tok", machine="m1"):
        self.songs = {str(100 + i): dict(s) for i, s in enumerate(songs)}
        self.puts, self.fail = [], set()
        self.machine = machine

        def handle(method, path, q, h, body):
            if path == "/identity":
                return 200, {}, {"MediaContainer": {"machineIdentifier": machine}}
            if h.get("X-Plex-Token") != token:
                return 401, {}, None
            if path == "/library/sections":
                return 200, {}, {"MediaContainer": {"Directory": [
                    {"key": "1", "type": "movie", "title": "Films", "Location": [{"path": "D:\\Films"}]},
                    {"key": "2", "type": "artist", "title": "Music",
                     "Location": [{"id": i, "path": r} for i, r in enumerate(roots)]}]}}
            if path == "/library/sections/2/all":
                assert q["type"] == "10"
                start, size = int(h["X-Plex-Container-Start"]), int(h["X-Plex-Container-Size"])
                items = list(self.songs.items())
                return 200, {}, {"MediaContainer": {"totalSize": len(items), "Metadata": [
                    self._item(k, s) for k, s in items[start:start + size]]}}
            if path == "/:/rate" and method == "PUT":
                if q["key"] in self.fail:
                    return 500, {}, None
                r = float(q["rating"])
                self.puts.append((q["key"], r))
                self.songs[q["key"]]["rating"] = None if r == -1 else r
                return 200, {}, None
            return 404, {}, None

        super().__init__(handle)

    @staticmethod
    def _item(key, s):
        files = s["file"] if isinstance(s["file"], list) else [s["file"]]
        d = {"ratingKey": key, "title": s.get("title"), "grandparentTitle": s.get("album_artist") or s.get("artist"),
             "parentTitle": s.get("album"), "parentIndex": s.get("disc", 1), "index": s.get("track"),
             "duration": int(s.get("duration", 200) * 1000), "Media": [{"Part": [{"file": f}]} for f in files]}
        if s.get("artist") != d["grandparentTitle"]:
            d["originalTitle"] = s.get("artist")
        if s.get("rating") is not None:
            d["userRating"] = s["rating"]
        return d


class FakeNavidrome(Fake):
    def __init__(self, songs, user="ted", password="pw", admin=True, library="Music Library"):
        self.songs = {f"nd{i}": dict(s) for i, s in enumerate(songs)}
        self.sets = []

        def handle(method, path, q, h, body):
            if path == "/auth/login":
                if body != {"username": user, "password": password}:
                    return 401, {}, {"error": "Invalid username or password"}
                return 200, {}, {"token": "jwt1", "username": user, "isAdmin": admin}
            if path == "/api/song":
                if not (h.get("X-ND-Authorization") or "").startswith("Bearer jwt"):
                    return 401, {}, None
                items = sorted(self.songs.items(), key=lambda kv: kv[1]["file"])
                page = items[int(q["_start"]):int(q["_end"])]
                out = []
                for k, s in page:
                    d = {"id": k, "path": s["file"], "libraryName": library, "title": s.get("title") or "",
                         "artist": s.get("artist") or "", "albumArtist": s.get("album_artist") or s.get("artist") or "",
                         "album": s.get("album") or "", "discNumber": s.get("disc", 1),
                         "trackNumber": s.get("track") or 0, "duration": s.get("duration", 200),
                         "missing": s.get("missing", False)}
                    if admin:
                        d["libraryPath"] = "/music"
                    if s.get("rating"):
                        d["rating"] = s["rating"]
                    out.append(d)
                return 200, {"X-Total-Count": str(len(items)), "X-ND-Authorization": "jwt2"}, out
            if path == "/rest/setRating":
                ok = q["u"] == user and q["t"] == hashlib.md5((password + q["s"]).encode()).hexdigest()
                r = int(q["rating"])
                if not ok or not 0 <= r <= 5 or q["id"] not in self.songs:
                    return 200, {}, {"subsonic-response": {"status": "failed", "error": {"code": 40, "message": "no"}}}
                self.songs[q["id"]]["rating"] = r
                self.sets.append((q["id"], r))
                return 200, {}, {"subsonic-response": {"status": "ok"}}
            return 404, {}, None

        super().__init__(handle)
