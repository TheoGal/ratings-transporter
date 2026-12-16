"""Settings, saved servers and undo backups, in %APPDATA%\\Ratings Transporter."""

from __future__ import annotations

import base64
import json
import os
import sys
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from . import APP_NAME
from .model import AppError
from .ratingsfile import write_json


def data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    d = base / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------- passwords

def _dpapi(name: str, data: bytes) -> bytes:
    """Windows' own encryption, tied to the signed-in Windows user."""
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    src, out = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    ok = getattr(crypt32, name)(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(out))
    if not ok:
        raise OSError(ctypes.get_last_error())
    try:
        return ctypes.string_at(out.data, out.size)
    finally:
        kernel32.LocalFree(out.data)


def protect(secret: str) -> str:
    raw = secret.encode()
    if sys.platform == "win32":
        raw = _dpapi("CryptProtectData", raw)
    return base64.b64encode(raw).decode()


def unprotect(text: str) -> str:
    """Empty when it was saved by another Windows user or PC."""
    try:
        raw = base64.b64decode(text)
        if sys.platform == "win32":
            raw = _dpapi("CryptUnprotectData", raw)
        return raw.decode()
    except (OSError, ValueError):
        return ""


# ------------------------------------------------------------------ servers

@dataclass
class Server:
    type: str  # "plex" or "navidrome"
    name: str = ""
    urls: list[str] = field(default_factory=list)  # Plex can have several addresses
    user: str = ""
    secret: str = ""  # Plex token or Navidrome password
    machine_id: str = ""  # Plex only
    insecure: bool = False
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    @property
    def url(self) -> str:
        return self.urls[0] if self.urls else ""


def load_servers() -> list[Server]:
    try:
        items = json.loads((data_dir() / "servers.json").read_text(encoding="utf-8"))
        return [Server(**{**s, "secret": unprotect(s["secret"])}) for s in items]
    except (OSError, ValueError, TypeError, KeyError):
        return []


def save_servers(servers: list[Server]) -> None:
    items = [{**asdict(s), "secret": protect(s.secret)} for s in servers]
    write_json(str(data_dir() / "servers.json"), items)


# ----------------------------------------------------------------- settings

@dataclass
class Settings:
    theme: str = "light"
    language: str = "en"
    geometry: str = ""
    overwrite: bool = True
    copy_zero: bool = True
    half_up: bool = True
    file_dir: str = ""
    client_id: str = field(default_factory=lambda: str(uuid.uuid4()))  # how Plex knows this copy of the app

    def save(self) -> None:
        write_json(str(data_dir() / "settings.json"), asdict(self))

    @classmethod
    def load(cls) -> "Settings":
        s = cls()
        try:
            data = json.loads((data_dir() / "settings.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return s
        for key, value in data.items():
            if hasattr(s, key) and isinstance(value, type(getattr(s, key))):
                setattr(s, key, value)
        return s


# ------------------------------------------------------------------ backups

BACKUP = "ratings-transporter-backup"


@dataclass
class Backup:
    path: Path
    created: str
    server_id: str
    server_name: str
    user: str
    source: str
    tracks: list[dict]


def backups_dir() -> Path:
    d = data_dir() / "backups"
    d.mkdir(exist_ok=True)
    return d


def save_backup(server: Server, source: str, rows) -> Path:
    """Keeps the ratings the target has now, for the tracks about to change."""
    now = datetime.now().astimezone()
    path = backups_dir() / f"{now:%Y-%m-%d %H-%M-%S-%f}.json"
    write_json(str(path), {
        "format": BACKUP, "version": 1, "created": now.isoformat(timespec="seconds"),
        "server_id": server.id, "server_name": server.name, "user": server.user, "source": source,
        "tracks": [{"id": r.track_id, "name": r.name, "folder": r.folder, "old": r.old, "new": r.new} for r in rows]})
    return path


def load_backup(path: Path) -> Backup:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        if d["format"] != BACKUP:
            raise ValueError
        for t in d["tracks"]:
            t["id"], t["name"], t["folder"], float(t["old"]), float(t["new"])
        return Backup(path, d["created"], d["server_id"], d["server_name"], d["user"], d["source"], d["tracks"])
    except (OSError, ValueError, KeyError, TypeError):
        raise AppError("err.file_format") from None


def list_backups() -> list[Backup]:
    out = []
    for p in sorted(backups_dir().glob("*.json"), reverse=True):
        try:
            out.append(load_backup(p))
        except AppError:
            continue
    return out
