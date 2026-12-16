"""Reads tracks from Plex and Navidrome and sets their ratings."""

from __future__ import annotations

import hashlib
import secrets
import threading

from . import APP_NAME, __version__
from .http import Http
from .model import AppError, Place, Track, split_path

PAGE = 500
PLEX_TRACK = 10


class Cancelled(Exception):
    pass


def _int(value, default=0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def plex_headers(client_id: str, token: str = "") -> dict:
    h = {"X-Plex-Product": APP_NAME, "X-Plex-Version": __version__, "X-Plex-Client-Identifier": client_id}
    if token:
        h["X-Plex-Token"] = token
    return h


class Plex:
    def __init__(self, server, client_id: str):
        self.http = Http(server.insecure)
        self.urls = [u.rstrip("/") for u in server.urls if u]
        self.machine_id = server.machine_id
        self.headers = plex_headers(client_id, server.secret)
        self.url = ""

    def connect(self) -> None:
        """Uses the first saved address that answers."""
        if self.url:
            return
        error = AppError("err.url", url="")
        for url in self.urls:
            try:
                # No token here: another device could have this address by now.
                _, j = self.http.request("GET", url + "/identity", timeout=(5, 10))
            except AppError as e:
                error = e
                continue
            found = ((j or {}).get("MediaContainer") or {}).get("machineIdentifier")
            if not found:
                error = AppError("err.not_plex", url=url)
                continue
            if self.machine_id and found != self.machine_id:
                error = AppError("err.other_plex", url=url)
                continue
            self.url, self.machine_id = url, found
            return
        raise error

    def _get(self, path, params=None, headers=None):
        _, j = self.http.request("GET", self.url + path, params=params, headers={**self.headers, **(headers or {})})
        if not isinstance(j, dict) or "MediaContainer" not in j:
            raise AppError("err.not_plex", url=self.url)
        return j["MediaContainer"]

    def check(self) -> None:
        self.connect()
        if not self._sections():
            raise AppError("err.no_music")

    def _sections(self):
        return [d for d in self._get("/library/sections").get("Directory") or [] if d.get("type") == "artist"]

    def tracks(self, progress=lambda done, total: None, stop: threading.Event | None = None) -> list[Track]:
        self.connect()
        sections = self._sections()
        if not sections:
            raise AppError("err.no_music")
        out: list[Track] = []
        for section in sections:
            name = section.get("title") or "Music"
            roots = [loc["path"] for loc in section.get("Location") or [] if loc.get("path")]
            start = 0
            while True:
                if stop and stop.is_set():
                    raise Cancelled
                mc = self._get(f"/library/sections/{section['key']}/all", {"type": PLEX_TRACK},
                               {"X-Plex-Container-Start": str(start), "X-Plex-Container-Size": str(PAGE)})
                items = mc.get("Metadata") or []
                out += [self._track(t, name, roots) for t in items]
                start += len(items)
                total = _int(mc.get("totalSize"), start)
                progress(len(out), len(out) - start + total)
                if not items or start >= total:
                    break
        return out

    @staticmethod
    def _track(t: dict, library: str, roots: list[str]) -> Track:
        files = [p["file"] for m in t.get("Media") or [] for p in m.get("Part") or [] if p.get("file")]
        album_artist = t.get("grandparentTitle") or ""
        places = [plex_place(f, library, roots) for f in files]
        if not places:  # a server that hides its paths: artist and album stand in for folders
            places = [Place((library, album_artist or "?", t.get("parentTitle") or "?"), t.get("title") or "?")]
        return Track(
            id=str(t["ratingKey"]), places=places, rating=round(float(t.get("userRating") or 0)) / 2,
            title=t.get("title") or "", artist=t.get("originalTitle") or album_artist, album_artist=album_artist,
            album=t.get("parentTitle") or "", disc=_int(t.get("parentIndex"), 1) or 1, track=_int(t.get("index")),
            duration=(t.get("duration") or 0) / 1000)

    def set_rating(self, track_id: str, rating: float) -> None:
        # Plex counts half stars (0-10); -1 removes the rating.
        self.http.request("PUT", self.url + "/:/rate", headers=self.headers, params={
            "key": track_id, "identifier": "com.plexapp.plugins.library",
            "rating": round(rating * 2) if rating else -1})


def plex_place(path: str, library: str, roots: list[str]) -> Place:
    """Splits a file path into its library folder and what is below it."""
    parts = split_path(path)
    best = None
    for root in roots:
        rp = split_path(root)
        if [p.casefold() for p in parts[:len(rp)]] == [p.casefold() for p in rp] and len(rp) < len(parts):
            if best is None or len(rp) > len(split_path(best)):
                best = root
    if best is None:
        return Place((library, *parts[:-1]), parts[-1])
    rest = parts[len(split_path(best)):]
    return Place((best.replace("\\", "/") if best[1:2] == ":" or best[:2] == "\\\\" else best, *rest[:-1]), rest[-1])


class Navidrome:
    def __init__(self, server):
        self.http = Http(server.insecure)
        self.url = server.url.rstrip("/")
        self.user = server.user
        self.password = server.secret
        self.jwt = ""

    def connect(self) -> None:
        _, j = self.http.request("POST", self.url + "/auth/login",
                                 json={"username": self.user, "password": self.password})
        if not isinstance(j, dict) or not j.get("token"):
            raise AppError("err.not_navidrome", url=self.url)
        self.jwt = j["token"]

    def check(self) -> None:
        self.connect()
        self._page(0, 1)

    def _page(self, start: int, end: int):
        headers, items = self.http.request(
            "GET", self.url + "/api/song", headers={"X-ND-Authorization": "Bearer " + self.jwt},
            params={"_start": start, "_end": end, "_sort": "path", "_order": "ASC"})
        if not isinstance(items, list):
            raise AppError("err.not_navidrome", url=self.url)
        fresh = headers.get("X-ND-Authorization")
        if fresh:
            self.jwt = fresh.removeprefix("Bearer ")
        return _int(headers.get("X-Total-Count")), items

    def tracks(self, progress=lambda done, total: None, stop: threading.Event | None = None) -> list[Track]:
        self.connect()
        out: list[Track] = []
        start = 0
        while True:
            if stop and stop.is_set():
                raise Cancelled
            total, items = self._page(start, start + PAGE)
            # Deleted files stay in Navidrome's list as "missing" until they are purged.
            out += [self._track(s) for s in items if not s.get("missing")]
            start += len(items)
            progress(start, max(total, start))
            if not items or start >= total:
                return out

    @staticmethod
    def _track(s: dict) -> Track:
        path, lib_path = s.get("path") or s.get("title") or "?", s.get("libraryPath") or ""
        if lib_path and path.startswith(lib_path.rstrip("/\\") + "/"):
            path = path[len(lib_path.rstrip("/\\")) + 1:]
        parts = split_path(path) or ["?"]
        # Only admins are told the library's path; its name is there for everyone.
        root = s.get("libraryName") or lib_path or "Music"
        return Track(
            id=s["id"], places=[Place((root, *parts[:-1]), parts[-1])], rating=float(s.get("rating") or 0),
            title=s.get("title") or "", artist=s.get("artist") or "", album_artist=s.get("albumArtist") or "",
            album=s.get("album") or "", disc=_int(s.get("discNumber"), 1) or 1, track=_int(s.get("trackNumber")),
            duration=float(s.get("duration") or 0))

    def set_rating(self, track_id: str, rating: float) -> None:
        salt = secrets.token_hex(8)
        _, j = self.http.request("GET", self.url + "/rest/setRating", params={
            "u": self.user, "s": salt, "t": hashlib.md5((self.password + salt).encode()).hexdigest(),
            "v": "1.16.1", "c": "ratings-transporter", "f": "json", "id": track_id, "rating": int(rating)})
        r = (j or {}).get("subsonic-response") or {}
        if r.get("status") != "ok":
            raise AppError("err.rejected", message=(r.get("error") or {}).get("message") or "?")


def open_server(server, client_id: str):
    return Plex(server, client_id) if server.type == "plex" else Navidrome(server)
