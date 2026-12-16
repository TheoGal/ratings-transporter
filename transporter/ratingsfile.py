"""The ratings file: readable JSON, one line of data per music file."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime

from .model import AppError, Folder, Track, under

FORMAT = "ratings-transporter"
VERSION = 1


@dataclass
class Entry:
    path: list[str]  # below the extracted folder, file name last
    rating: float
    title: str = ""
    artist: str = ""
    album_artist: str = ""
    album: str = ""
    disc: int = 1
    track: int = 0
    duration: float = 0.0


@dataclass
class RatingsFile:
    server: str
    server_type: str
    user: str
    folder: str
    created: str
    entries: list[Entry] = field(default_factory=list)

    @property
    def rated(self) -> int:
        return sum(1 for e in self.entries if e.rating)


def collect(tracks: list[Track], folder: Folder) -> list[Entry]:
    """Entries for every file under the folder, unrated ones included."""
    out = []
    for t in tracks:
        for place in t.places:
            rel = under(place, folder)
            if rel:
                out.append(Entry(list(rel), t.rating, t.title, t.artist, t.album_artist, t.album,
                                 t.disc, t.track, round(t.duration, 1)))
    out.sort(key=lambda e: [p.casefold() for p in e.path])
    return out


def extract(server, tracks: list[Track], folder: Folder) -> RatingsFile:
    return RatingsFile(server.name, server.type, server.user, "/".join(folder),
                       datetime.now().astimezone().isoformat(timespec="seconds"), collect(tracks, folder))


def default_name(folder: Folder) -> str:
    """The folder's own name, without what Windows does not allow in file names."""
    last = re.split(r"[/\\]", folder[-1].rstrip("/\\"))[-1]
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", last).rstrip(". ")
    if not name.strip("_ ") or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name):
        name = f"ratings {name}".rstrip("_ ")
    return name + ".json"


def write_json(path: str, data: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def save(rf: RatingsFile, path: str) -> None:
    write_json(path, {
        "format": FORMAT, "version": VERSION, "created": rf.created,
        "server": rf.server, "server_type": rf.server_type, "user": rf.user, "folder": rf.folder,
        "tracks": [{**asdict(e), "path": "/".join(e.path)} for e in rf.entries]})


def load(path: str) -> RatingsFile:
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except OSError as e:
        raise AppError("err.file_read", message=e.strerror or str(e)) from None
    except ValueError:
        raise AppError("err.file_format") from None
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise AppError("err.file_format")
    if data.get("version", 0) > VERSION:
        raise AppError("err.file_newer")
    try:
        entries = [_entry(t) for t in data["tracks"]]
        return RatingsFile(str(data["server"]), str(data["server_type"]), str(data.get("user") or ""),
                           str(data["folder"]), str(data["created"]), entries)
    except (KeyError, TypeError, ValueError, AttributeError):
        raise AppError("err.file_format") from None


def _entry(t: dict) -> Entry:
    rating = float(t["rating"] or 0)
    if not 0 <= rating <= 5 or rating * 2 != int(rating * 2):
        raise ValueError(rating)
    path = [p for p in t["path"].split("/") if p]
    if not path:
        raise ValueError("path")
    return Entry(path, rating, str(t.get("title") or ""), str(t.get("artist") or ""),
                 str(t.get("album_artist") or ""), str(t.get("album") or ""),
                 int(t.get("disc") or 1), int(t.get("track") or 0), float(t.get("duration") or 0))
