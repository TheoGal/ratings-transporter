"""What the rest of the app works with: tracks, folders and errors."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# A folder is a tuple of names. The first one is the library root as the server
# reports it ("D:/Music", "Music Library"), the rest are folders below it.
Folder = tuple


class AppError(Exception):
    """An error with a text the user can read. `key` is a key of texts.py."""

    def __init__(self, key: str, **kw):
        super().__init__(key)
        self.key = key
        self.kw = kw


class ConnectError(AppError):
    """The server cannot be reached: trying the next track makes no sense."""


@dataclass
class Place:
    folder: Folder
    name: str  # file name


@dataclass
class Track:
    id: str
    places: list[Place]
    rating: float  # stars, 0-5 in halves; 0 = unrated
    title: str = ""
    artist: str = ""
    album_artist: str = ""
    album: str = ""
    disc: int = 1
    track: int = 0
    duration: float = 0.0


def split_path(path: str, windows: bool | None = None) -> list[str]:
    """Folder and file names of a path. Backslashes only separate on Windows paths."""
    if windows is None:
        windows = bool(re.match(r"^([A-Za-z]:|\\\\)", path))
    if windows:
        path = path.replace("\\", "/")
    return [p for p in path.split("/") if p]


def fold(text: str) -> str:
    """Same text whatever the case, spacing or accent encoding."""
    return " ".join(unicodedata.normalize("NFC", str(text or "")).casefold().split())


def fold_parts(parts) -> tuple:
    return tuple(unicodedata.normalize("NFC", p).casefold() for p in parts)


def under(place: Place, folder: Folder):
    """Names below `folder`, file name included, or None when the track is elsewhere."""
    n = len(folder)
    if place.folder[:n] != tuple(folder):
        return None
    return (*place.folder[n:], place.name)
