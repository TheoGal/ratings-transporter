"""Sign in with Plex: a PIN is approved in the browser, then the servers are listed.

https://forums.plex.tv/t/authenticating-with-plex/609370
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from urllib.parse import urlencode

from . import APP_NAME
from .http import Http
from .model import AppError, ConnectError
from .servers import Cancelled, plex_headers

API = "https://plex.tv/api/v2"
WAIT_SECONDS = 600


@dataclass
class PlexServer:
    name: str
    token: str
    machine_id: str
    owned: bool
    urls: list[str] = field(default_factory=list)


def sign_in(client_id: str, open_browser, stop: threading.Event, pause: float = 1.0) -> tuple[str, list[PlexServer]]:
    """Opens the browser and waits for the approval. Returns (user name, servers)."""
    http, headers = Http(), plex_headers(client_id)
    _, pin = http.request("POST", API + "/pins", params={"strong": "true"}, headers=headers)
    if not isinstance(pin, dict) or not pin.get("code"):
        raise AppError("err.plex_login")
    open_browser("https://app.plex.tv/auth#?" + urlencode({
        "clientID": client_id, "code": pin["code"], "context[device][product]": APP_NAME}))
    deadline = time.monotonic() + WAIT_SECONDS
    token = None
    while not token:
        if stop.wait(pause):
            raise Cancelled
        if time.monotonic() > deadline:
            raise AppError("err.plex_login_timeout")
        try:
            _, j = http.request("GET", f"{API}/pins/{pin['id']}", params={"code": pin["code"]}, headers=headers)
        except ConnectError:
            continue  # a short network drop while the user is in the browser
        token = (j or {}).get("authToken")
    headers = plex_headers(client_id, token)
    _, user = http.request("GET", API + "/user", headers=headers)
    _, found = http.request("GET", API + "/resources", headers=headers,
                            params={"includeHttps": 1, "includeRelay": 1, "includeIPv6": 1})
    user = user or {}
    return user.get("username") or user.get("title") or "", parse_resources(found or [], token)


def parse_resources(items: list[dict], account_token: str) -> list[PlexServer]:
    out = []
    for r in items:
        if "server" not in (r.get("provides") or "").split(","):
            continue
        urls = []
        conns = r.get("connections") or []
        # Home network first, then the internet address, Plex's slow relay last.
        for c in sorted(conns, key=lambda c: (bool(c.get("relay")), not c.get("local"), bool(c.get("IPv6")))):
            urls.append(c.get("uri"))
            if c.get("local") and not c.get("IPv6") and not r.get("httpsRequired"):
                # Some routers block the plex.direct names; the plain address still works.
                urls.append(f"http://{c.get('address')}:{c.get('port')}")
        urls = list(dict.fromkeys(u for u in urls if u))
        out.append(PlexServer(r.get("name") or "Plex", r.get("accessToken") or account_token,
                              r.get("clientIdentifier") or "", bool(r.get("owned")), urls))
    out.sort(key=lambda s: (not s.owned, s.name.casefold()))
    return out
