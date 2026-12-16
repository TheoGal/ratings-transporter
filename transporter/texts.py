"""Every text of the window."""

from __future__ import annotations

TEXTS = {
    "top.theme": "Theme", "theme.light": "Light", "theme.dark": "Dark",
    "tab.servers": "Servers", "tab.extract": "Extract", "tab.load": "Load", "tab.undo": "Undo",

    "servers.help": "Ratings belong to a user. To use two users of the same server, add it twice.",
    "servers.add": "Add server...", "servers.edit": "Edit...", "servers.remove": "Remove",
    "servers.remove_ask": "Remove \"{name}\" from the list? Nothing changes on the server itself.",
    "col.name": "Name", "col.type": "Type", "col.user": "User",

    "dlg.add": "Add server", "dlg.edit": "Edit server", "dlg.type": "Type", "dlg.name": "Name",
    "dlg.url": "Address", "dlg.user": "User", "dlg.password": "Password", "dlg.token": "Token",
    "dlg.server": "Server", "dlg.signin": "Sign in with Plex",
    "dlg.signin_help": "Or fill in the address and token yourself.",
    "dlg.waiting": "Waiting for you to sign in, in the browser...",
    "dlg.finding": "Looking for a working address...",
    "dlg.no_address": "No address of this server answered from this computer. You can type one.",
    "dlg.signed": "Signed in as {user}. Choose a server.", "dlg.no_servers": "This account has no Plex servers.",
    "dlg.insecure": "Accept a self-signed certificate",
    "dlg.testing": "Testing the connection...", "dlg.save": "Save", "dlg.cancel": "Cancel",
    "dlg.save_anyway": "{error}\n\nSave it anyway?", "dlg.missing": "Fill in the address and the login.",

    "pick.server": "Server", "pick.target": "Load into", "pick.read": "Read folders",
    "col.folder": "Folder", "col.tracks": "Tracks", "col.rated": "Rated",
    "extract.button": "Extract ratings...", "extract.none": "Choose a folder. Its subfolders are included.",
    "extract.selected": "{tracks} tracks, {rated} rated (subfolders included)",
    "load.file": "File", "load.browse": "Browse...",
    "load.info": "{folder}, from {server}\nExtracted {date}: {tracks} tracks, {rated} rated",
    "load.nofile": "Choose a ratings file.",
    "load.folder": "Choose the same folder on the target server:",
    "load.overwrite": "Overwrite existing ratings", "load.yes": "Yes", "load.no": "No, only fill in unrated tracks",
    "load.zero": "Copy 0 ratings (unrated in the file becomes unrated here)",
    "load.half": "Half stars on Navidrome", "half.up": "Round up (3.5 becomes 4)", "half.down": "Round down (3.5 becomes 3)",
    "load.preview": "Preview",
    "undo.help": "Before every load, the ratings it is about to change are saved here.",
    "undo.preview": "Preview undo", "undo.folder": "Open folder",
    "col.date": "Date", "col.server": "Server", "col.count": "Ratings", "col.file": "File",

    "hint.servers": "Add your Plex and Navidrome servers, then go to Extract.",
    "hint.extract": "Choose a server, read its folders and select one.",
    "hint.load": "Choose a file, a target server and a folder, then press Preview.\nNothing changes until you press Apply.",
    "hint.undo": "Choose a load from the list and press Preview undo.",
    "hint.reading": "Reading {name}...",
    "results.show": "Show", "filter.all": "All", "btn.tick": "Tick shown", "btn.untick": "Untick shown",
    "col.track": "Track", "col.rating": "Rating", "col.artist": "Artist", "col.album": "Album",
    "col.now": "Now", "col.after": "After", "col.status": "Change", "col.note": "Details",
    "status.clear": "cleared", "status.change": "changed", "status.new": "new rating",
    "status.ambiguous": "unclear", "status.not_found": "not found", "status.kept": "kept",
    "status.same": "same", "status.extra": "not in file",
    "result.done": "done", "result.failed": "failed",
    "note.same_path": "more than one track has this path", "note.same_tags": "more than one track fits",
    "note.same_target": "several files in the list are this track, with different ratings",
    "note.by_tags": "matched by tags, the path differs",
    "note.half_kept": "Plex half star kept: it rounds to the same rating",
    "note.has_rating": "already has a rating", "note.zero_off": "unrated in the file",
    "note.changed_later": "changed again after the load, so not ticked",
    "btn.apply": "Apply", "btn.stop": "Stop",
    "apply.ask": "Change {n} ratings on {server}?\n\n{new} new, {change} changed, {clear} cleared\n\n"
                 "The current ratings are saved first. The Undo tab brings them back.",
    "apply.ask_undo": "Bring back {n} ratings on {server}?",

    "state.idle": "Ready", "state.reading": "Reading {name}: {done} of {total} tracks",
    "state.connecting": "Connecting to {name}...",
    "state.read": "{name}: {tracks} tracks, {rated} rated",
    "state.saved": "Saved {tracks} tracks ({rated} rated) to {file}",
    "state.preview": "Preview only, nothing has changed yet",
    "state.nothing": "Nothing to change",
    "state.applying": "Changing ratings: {done} of {total}",
    "state.applied": "Done: {done} ratings changed on {name}",
    "state.applied_failed": "{done} changed, {failed} failed. Press Apply to retry the failed ones.",
    "state.stopped": "Stopped", "state.stopping": "Stopping...",
    "state.error": "Something went wrong",
    "counts.ticked": "{n} ticked",
    "type.files": "Ratings files",

    "err.url": "The address is not valid.",
    "err.connect": "Cannot reach {url}. Check the address, the port and that the server is on.",
    "err.timeout": "{url} did not answer in time.",
    "err.ssl": "The certificate of {url} is not valid. If it is your own self-signed one, "
               "allow it in the server's settings.",
    "err.login": "The server refused the login. Check the user and password, or sign in to Plex again.",
    "err.http": "{url} answered with error {code}.",
    "err.not_plex": "{url} is not a Plex server.", "err.other_plex": "{url} is a different Plex server.",
    "err.not_navidrome": "{url} is not a Navidrome server.",
    "err.no_music": "This Plex server has no music library that you can see.",
    "err.rejected": "Navidrome refused the change: {message}",
    "err.plex_login": "Plex did not start the sign-in. Try again in a while.",
    "err.plex_login_timeout": "The sign-in was not completed in time. Try again.",
    "err.file_read": "Cannot open the file: {message}", "err.file_write": "Cannot save the file: {message}",
    "err.file_format": "This is not a ratings file, or it is damaged.",
    "err.file_newer": "This file was made by a newer version of the app.",
    "err.undo_server": "The server \"{name}\" of this load is no longer in the Servers tab, or has another user now.",
    "err.unexpected": "Unexpected error: {message}",
}

def t(key: str, **kw) -> str:
    text = TEXTS[key]
    return text.format(**kw) if kw else text


def error_text(e: Exception) -> str:
    from .model import AppError

    if isinstance(e, AppError):
        return t(e.key, **e.kw)
    return t("err.unexpected", message=f"{e.__class__.__name__}: {e}")
