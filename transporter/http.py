"""Small JSON client with errors the user can read."""

from __future__ import annotations

import requests

from .model import AppError, ConnectError


class Http:
    def __init__(self, insecure: bool = False):
        self.session = requests.Session()
        self.session.verify = True
        self.insecure = insecure
        if insecure:
            requests.packages.urllib3.disable_warnings()

    def request(self, method: str, url: str, *, params=None, headers=None, json=None, timeout=(8, 90)):
        """Returns (response headers, parsed JSON or None)."""
        host = url.split("?")[0]
        try:
            r = self.session.request(
                method, url, params=params, json=json, timeout=timeout,
                verify=False if self.insecure else None,
                headers={"Accept": "application/json", **(headers or {})})
        except requests.exceptions.SSLError:
            raise ConnectError("err.ssl", url=host) from None
        except requests.exceptions.Timeout:
            raise ConnectError("err.timeout", url=host) from None
        except requests.exceptions.ConnectionError:
            raise ConnectError("err.connect", url=host) from None
        except (requests.exceptions.RequestException, ValueError):
            raise AppError("err.url", url=host) from None
        if r.status_code in (401, 403):
            raise AppError("err.login")
        if r.status_code >= 400:
            raise AppError("err.http", code=r.status_code, url=host)
        if not r.content.strip():
            return r.headers, None
        try:
            return r.headers, r.json()
        except ValueError:
            return r.headers, None
