"""Decides what a load would change. Nothing here talks to a server."""

from __future__ import annotations

import math
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass

from .model import Folder, Track, fold, fold_parts, under
from .ratingsfile import Entry

# What happens to a track. The first three change the target.
CLEAR, CHANGE, NEW = "clear", "change", "new"
AMBIGUOUS, NOT_FOUND, KEPT, SAME, EXTRA = "ambiguous", "not_found", "kept", "same", "extra"
ORDER = [CLEAR, CHANGE, NEW, AMBIGUOUS, NOT_FOUND, KEPT, SAME, EXTRA]
CHANGES = (CLEAR, CHANGE, NEW)


@dataclass
class Options:
    overwrite: bool = True
    copy_zero: bool = True
    half_up: bool = True


@dataclass
class Row:
    status: str
    name: str
    folder: str
    old: float | None = None  # now on the target
    new: float | None = None  # after applying
    track_id: str = ""
    note: str = ""  # key of texts.py
    ticked: bool = False
    result: str = ""  # "", "done" or "failed"
    error: Exception | None = None
    index: int = 0  # place in the table


def whole(rating: float, half_up: bool) -> float:
    """Navidrome only has whole stars."""
    return float(math.ceil(rating) if half_up else math.floor(rating))


def status_of(old: float, new: float) -> str:
    if old == new:
        return SAME
    return CLEAR if not new else CHANGE if old else NEW


def build(entries: list[Entry], source_type: str, tracks: list[Track], target_type: str,
          folder: Folder, opt: Options) -> list[Row]:
    """One row per track: what is in the file against what is in the target folder."""
    by_id: dict[str, Track] = {}
    rel_of: dict[str, tuple] = {}
    exact, loose = defaultdict(set), defaultdict(set)
    for t in tracks:
        for place in t.places:
            rel = under(place, folder)
            if rel:
                by_id[t.id] = t
                rel_of.setdefault(t.id, rel)
                exact[fold_case_kept(rel)].add(t.id)
                loose[fold_parts(rel)].add(t.id)

    hits: dict[str, list[tuple[Entry, str]]] = defaultdict(list)
    rows: list[Row] = []
    rest: list[Entry] = []

    def unmatched(e: Entry, status: str, note: str = ""):
        rows.append(Row(status, e.path[-1], "/".join(e.path[:-1]), None, e.rating, note=note))

    for e in entries:
        ids = exact.get(fold_case_kept(e.path)) or loose.get(fold_parts(e.path)) or ()
        if len(ids) == 1:
            hits[next(iter(ids))].append((e, ""))
        elif ids:
            unmatched(e, AMBIGUOUS, "note.same_path")
        else:
            rest.append(e)

    # Moved or renamed files: same album, disc, number and title, and only one such track on each side.
    by_tags = defaultdict(list)
    for t in by_id.values():
        if t.id not in hits and t.title:
            by_tags[_tag_key(t)].append(t)
    wanted = Counter(_tag_key(e) for e in rest)
    for e in rest:
        found = [t for t in by_tags.get(_tag_key(e), ()) if _same_song(e, t)] if e.title else []
        if not found:
            unmatched(e, NOT_FOUND)
        elif len(found) > 1 or wanted[_tag_key(e)] > 1:
            unmatched(e, AMBIGUOUS, "note.same_tags")
        else:
            hits[found[0].id].append((e, "note.by_tags"))

    for tid, matched in hits.items():
        t, (e, note) = by_id[tid], matched[0]
        rel = rel_of[tid]
        if len({m.rating for m, _ in matched}) > 1:
            for m, _ in matched:
                unmatched(m, AMBIGUOUS, "note.same_target")
            continue
        new = whole(e.rating, opt.half_up) if target_type == "navidrome" else e.rating
        row = Row(status_of(t.rating, new), rel[-1], "/".join(rel[:-1]), t.rating, new, tid, note)
        if row.status == CHANGE or row.status == CLEAR:
            if source_type == "navidrome" and t.rating % 1 and whole(t.rating, opt.half_up) == e.rating:
                row.status, row.note = SAME, "note.half_kept"
            elif not opt.overwrite:
                row.status, row.note = KEPT, "note.has_rating"
            elif row.status == CLEAR and not opt.copy_zero:
                row.status, row.note = KEPT, "note.zero_off"
        row.ticked = row.status in CHANGES
        rows.append(row)

    for tid, t in by_id.items():
        if tid not in hits:
            rel = rel_of[tid]
            rows.append(Row(EXTRA, rel[-1], "/".join(rel[:-1]), t.rating, None, tid))
    return sort_rows(rows)


def build_undo(saved: list[dict], tracks: list[Track]) -> list[Row]:
    """Rows that bring back the ratings saved before a load."""
    by_id = {t.id: t for t in tracks}
    rows = []
    for s in saved:
        t = by_id.get(s["id"])
        if t is None:
            rows.append(Row(NOT_FOUND, s["name"], s["folder"], None, s["old"]))
            continue
        row = Row(status_of(t.rating, s["old"]), s["name"], s["folder"], t.rating, s["old"], t.id)
        row.ticked = row.status in CHANGES
        if row.ticked and t.rating != s["new"]:
            row.ticked, row.note = False, "note.changed_later"
        rows.append(row)
    return sort_rows(rows)


def sort_rows(rows: list[Row]) -> list[Row]:
    return sorted(rows, key=lambda r: (ORDER.index(r.status), r.folder.casefold(), r.name.casefold()))


def suggest_folder(entries: list[Entry], tracks: list[Track]) -> Folder | None:
    """The target folder where most of the file's paths exist as they are."""
    by_name = defaultdict(list)
    for t in tracks:
        for p in t.places:
            by_name[fold_parts([p.name])].append(p)
    votes: Counter = Counter()
    step = max(1, len(entries) // 400)
    for e in entries[::step]:
        above = fold_parts(e.path[:-1])
        n = len(above)
        for p in by_name.get(fold_parts(e.path[-1:]), ()):
            if len(p.folder) > n and (n == 0 or fold_parts(p.folder[-n:]) == above):
                votes[p.folder[:len(p.folder) - n]] += 1
    return votes.most_common(1)[0][0] if votes else None


def fold_case_kept(parts) -> tuple:
    return tuple(unicodedata.normalize("NFC", p) for p in parts)


def _tag_key(x) -> tuple:
    return fold(x.album), x.disc or 1, x.track or 0, fold(x.title)


def _same_song(e: Entry, t: Track) -> bool:
    if e.duration and t.duration and abs(e.duration - t.duration) > 10:
        return False
    a = {fold(e.artist), fold(e.album_artist)} - {""}
    b = {fold(t.artist), fold(t.album_artist)} - {""}
    return bool(a & b) if a and b else bool(e.album)
