"""Texts in English and Greek."""

from __future__ import annotations

LANGUAGES = [("en", "English"), ("el", "Ελληνικά")]

EN = {
    "top.theme": "Theme", "top.language": "Language", "theme.light": "Light", "theme.dark": "Dark",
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

EL = {
    "top.theme": "Θέμα", "top.language": "Γλώσσα", "theme.light": "Φωτεινό", "theme.dark": "Σκούρο",
    "tab.servers": "Server", "tab.extract": "Εξαγωγή", "tab.load": "Φόρτωση", "tab.undo": "Αναίρεση",

    "servers.help": "Οι βαθμολογίες ανήκουν σε χρήστη. Για δύο χρήστες του ίδιου server, προσθέστε τον δύο φορές.",
    "servers.add": "Προσθήκη...", "servers.edit": "Αλλαγή...", "servers.remove": "Αφαίρεση",
    "servers.remove_ask": "Αφαίρεση του «{name}» από τη λίστα; Στον ίδιο τον server δεν αλλάζει τίποτα.",
    "col.name": "Όνομα", "col.type": "Τύπος", "col.user": "Χρήστης",

    "dlg.add": "Προσθήκη server", "dlg.edit": "Αλλαγή server", "dlg.type": "Τύπος", "dlg.name": "Όνομα",
    "dlg.url": "Διεύθυνση", "dlg.user": "Χρήστης", "dlg.password": "Κωδικός", "dlg.token": "Token",
    "dlg.server": "Server", "dlg.signin": "Σύνδεση με Plex",
    "dlg.signin_help": "Ή συμπληρώστε μόνοι σας διεύθυνση και token.",
    "dlg.waiting": "Αναμονή για τη σύνδεσή σας στον browser...",
    "dlg.finding": "Αναζήτηση διεύθυνσης που απαντάει...",
    "dlg.no_address": "Καμία διεύθυνση αυτού του server δεν απάντησε από αυτόν τον υπολογιστή. Μπορείτε να γράψετε μία.",
    "dlg.signed": "Συνδεθήκατε ως {user}. Επιλέξτε server.", "dlg.no_servers": "Ο λογαριασμός δεν έχει Plex server.",
    "dlg.insecure": "Αποδοχή self-signed πιστοποιητικού",
    "dlg.testing": "Δοκιμή σύνδεσης...", "dlg.save": "Αποθήκευση", "dlg.cancel": "Άκυρο",
    "dlg.save_anyway": "{error}\n\nΑποθήκευση παρ' όλα αυτά;", "dlg.missing": "Συμπληρώστε τη διεύθυνση και τα στοιχεία σύνδεσης.",

    "pick.server": "Server", "pick.target": "Φόρτωση σε", "pick.read": "Ανάγνωση φακέλων",
    "col.folder": "Φάκελος", "col.tracks": "Κομμάτια", "col.rated": "Με βαθμό",
    "extract.button": "Εξαγωγή βαθμολογιών...", "extract.none": "Επιλέξτε φάκελο. Οι υποφάκελοι περιλαμβάνονται.",
    "extract.selected": "{tracks} κομμάτια, {rated} με βαθμό (μαζί με τους υποφακέλους)",
    "load.file": "Αρχείο", "load.browse": "Επιλογή...",
    "load.info": "{folder}, από {server}\nΕξαγωγή {date}: {tracks} κομμάτια, {rated} με βαθμό",
    "load.nofile": "Επιλέξτε ένα αρχείο βαθμολογιών.",
    "load.folder": "Επιλέξτε τον ίδιο φάκελο στον server προορισμού:",
    "load.overwrite": "Αντικατάσταση υπαρχουσών βαθμολογιών", "load.yes": "Ναι",
    "load.no": "Όχι, μόνο στα κομμάτια χωρίς βαθμό",
    "load.zero": "Αντιγραφή και των 0 (σβήνουν τον βαθμό εδώ)",
    "load.half": "Μισά αστέρια στο Navidrome", "half.up": "Προς τα πάνω (3.5 σε 4)", "half.down": "Προς τα κάτω (3.5 σε 3)",
    "load.preview": "Προεπισκόπηση",
    "undo.help": "Πριν από κάθε φόρτωση αποθηκεύονται εδώ οι βαθμολογίες που πρόκειται να αλλάξουν.",
    "undo.preview": "Προεπισκόπηση αναίρεσης", "undo.folder": "Άνοιγμα φακέλου",
    "col.date": "Ημερομηνία", "col.server": "Server", "col.count": "Βαθμοί", "col.file": "Αρχείο",

    "hint.servers": "Προσθέστε τους server Plex και Navidrome και μετά πηγαίνετε στην Εξαγωγή.",
    "hint.extract": "Επιλέξτε server, διαβάστε τους φακέλους του και διαλέξτε έναν.",
    "hint.load": "Επιλέξτε αρχείο, server προορισμού και φάκελο, και πατήστε Προεπισκόπηση.\nΤίποτα δεν αλλάζει πριν πατήσετε Εφαρμογή.",
    "hint.undo": "Επιλέξτε μια φόρτωση από τη λίστα και πατήστε Προεπισκόπηση αναίρεσης.",
    "hint.reading": "Ανάγνωση: {name}...",
    "results.show": "Εμφάνιση", "filter.all": "Όλα", "btn.tick": "Επιλογή όσων φαίνονται", "btn.untick": "Αποεπιλογή",
    "col.track": "Κομμάτι", "col.rating": "Βαθμός", "col.artist": "Καλλιτέχνης", "col.album": "Άλμπουμ",
    "col.now": "Τώρα", "col.after": "Μετά", "col.status": "Αλλαγή", "col.note": "Λεπτομέρειες",
    "status.clear": "σβήνεται", "status.change": "αλλάζει", "status.new": "νέος βαθμός",
    "status.ambiguous": "ασαφές", "status.not_found": "δεν βρέθηκε", "status.kept": "μένει",
    "status.same": "ίδιο", "status.extra": "εκτός αρχείου",
    "result.done": "έγινε", "result.failed": "απέτυχε",
    "note.same_path": "περισσότερα από ένα κομμάτια έχουν αυτή τη διαδρομή", "note.same_tags": "ταιριάζουν περισσότερα από ένα κομμάτια",
    "note.same_target": "πολλά αρχεία της λίστας είναι αυτό το κομμάτι, με διαφορετικούς βαθμούς",
    "note.by_tags": "ταίριαξε από τα tags, η διαδρομή διαφέρει",
    "note.half_kept": "έμεινε το μισό αστέρι του Plex: στρογγυλοποιείται στον ίδιο βαθμό",
    "note.has_rating": "έχει ήδη βαθμό", "note.zero_off": "χωρίς βαθμό στο αρχείο",
    "note.changed_later": "άλλαξε ξανά μετά τη φόρτωση, γι' αυτό δεν επιλέχθηκε",
    "btn.apply": "Εφαρμογή", "btn.stop": "Διακοπή",
    "apply.ask": "Αλλαγή {n} βαθμολογιών στο {server};\n\n{new} νέες, {change} αλλάζουν, {clear} σβήνονται\n\n"
                 "Οι τωρινές βαθμολογίες αποθηκεύονται πρώτα. Τις επαναφέρετε από την καρτέλα Αναίρεση.",
    "apply.ask_undo": "Επαναφορά {n} βαθμολογιών στο {server};",

    "state.idle": "Έτοιμο", "state.reading": "Ανάγνωση {name}: {done} από {total} κομμάτια",
    "state.connecting": "Σύνδεση με {name}...",
    "state.read": "{name}: {tracks} κομμάτια, {rated} με βαθμό",
    "state.saved": "Αποθηκεύτηκαν {tracks} κομμάτια ({rated} με βαθμό) στο {file}",
    "state.preview": "Μόνο προεπισκόπηση, δεν έχει αλλάξει τίποτα ακόμα",
    "state.nothing": "Δεν υπάρχει κάτι να αλλάξει",
    "state.applying": "Αλλαγή βαθμολογιών: {done} από {total}",
    "state.applied": "Τέλος: άλλαξαν {done} βαθμολογίες στο {name}",
    "state.applied_failed": "{done} άλλαξαν, {failed} απέτυχαν. Πατήστε Εφαρμογή για να δοκιμάσουν ξανά.",
    "state.stopped": "Διακόπηκε", "state.stopping": "Διακοπή...",
    "state.error": "Κάτι πήγε στραβά",
    "counts.ticked": "{n} επιλεγμένα",
    "type.files": "Αρχεία βαθμολογιών",

    "err.url": "Η διεύθυνση δεν είναι έγκυρη.",
    "err.connect": "Το {url} δεν απαντάει. Ελέγξτε τη διεύθυνση, τη θύρα και αν είναι ανοιχτός ο server.",
    "err.timeout": "Το {url} δεν απάντησε εγκαίρως.",
    "err.ssl": "Το πιστοποιητικό του {url} δεν είναι έγκυρο. Αν είναι δικό σας self-signed, "
               "επιτρέψτε το στις ρυθμίσεις του server.",
    "err.login": "Ο server δεν δέχτηκε τη σύνδεση. Ελέγξτε χρήστη και κωδικό, ή συνδεθείτε ξανά στο Plex.",
    "err.http": "Το {url} απάντησε με σφάλμα {code}.",
    "err.not_plex": "Το {url} δεν είναι Plex server.", "err.other_plex": "Το {url} είναι άλλος Plex server.",
    "err.not_navidrome": "Το {url} δεν είναι Navidrome server.",
    "err.no_music": "Αυτός ο Plex server δεν έχει μουσική βιβλιοθήκη που να βλέπετε.",
    "err.rejected": "Το Navidrome δεν δέχτηκε την αλλαγή: {message}",
    "err.plex_login": "Το Plex δεν ξεκίνησε τη σύνδεση. Δοκιμάστε ξανά σε λίγο.",
    "err.plex_login_timeout": "Η σύνδεση δεν ολοκληρώθηκε εγκαίρως. Δοκιμάστε ξανά.",
    "err.file_read": "Το αρχείο δεν ανοίγει: {message}", "err.file_write": "Το αρχείο δεν αποθηκεύεται: {message}",
    "err.file_format": "Δεν είναι αρχείο βαθμολογιών, ή έχει χαλάσει.",
    "err.file_newer": "Το αρχείο φτιάχτηκε με νεότερη έκδοση της εφαρμογής.",
    "err.undo_server": "Ο server «{name}» αυτής της φόρτωσης δεν υπάρχει πια στην καρτέλα Server, ή έχει άλλον χρήστη.",
    "err.unexpected": "Απρόσμενο σφάλμα: {message}",
}

STRINGS = {"en": EN, "el": EL}
_lang = "en"


def set_language(code: str) -> None:
    global _lang
    _lang = code if code in STRINGS else "en"


def t(key: str, **kw) -> str:
    text = STRINGS[_lang].get(key) or EN.get(key, key)
    return text.format(**kw) if kw else text


def error_text(e: Exception) -> str:
    from .model import AppError

    if isinstance(e, AppError):
        return t(e.key, **e.kw)
    return t("err.unexpected", message=f"{e.__class__.__name__}: {e}")
