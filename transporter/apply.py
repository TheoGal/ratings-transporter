"""Writes the ticked rows to the server, one by one."""

from __future__ import annotations

import threading

from .model import AppError, ConnectError

GIVE_UP_AFTER = 5  # connection failures in a row


def apply_rows(client, rows, on_row, stop: threading.Event) -> None:
    """Sets every row's new rating. Failed tracks are noted and skipped; a dead connection ends the run."""
    client.connect()
    broken = 0
    for row in rows:
        if stop.is_set():
            return
        try:
            client.set_rating(row.track_id, row.new)
        except AppError as e:
            row.result, row.error = "failed", e
            broken = broken + 1 if isinstance(e, ConnectError) else 0
        else:
            row.result, row.error, broken = "done", None, 0
        on_row(row)
        if broken >= GIVE_UP_AFTER:
            raise row.error
