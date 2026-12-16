<p align="center">
  <img src="assets/icon.png" width="128" alt="Ratings Transporter">
</p>

<h1 align="center">Ratings Transporter</h1>

<p align="center"><a href="#ελληνικά">Ελληνικά</a></p>

<p align="center">
  <img src="assets/screenshot-en.png" alt="Ratings Transporter screenshot">
</p>

> Vibe-coded: this app was written with AI (Claude), tested and directed by me.

Saves the track ratings of a music folder from Plex or Navidrome to a file, and
loads them into another server: Plex to Navidrome, Navidrome to Plex, or
between two servers of the same kind. Windows.

## Use

1. Download [RatingsTransporter.exe](https://github.com/TheoGal/ratings-transporter/releases/latest/download/RatingsTransporter.exe) from the [latest release](https://github.com/TheoGal/ratings-transporter/releases/latest).
2. **Servers**: add your servers. For Plex, press **Sign in with Plex**.
3. **Extract**: choose a server and a folder, and save its ratings to a file.
4. **Load**: the file you just extracted is already there, or choose another one. Choose the other server and the same folder there. **Preview** shows every change, **Apply** makes them.

## Good to know

- It is not a sync. It copies once, when you press Apply.
- By default the target ends up with the same ratings as the file, so tracks that are unrated in the file **lose their rating** on the target. Both options are on the Load tab.
- Tracks of the target that are not in the file are never touched.
- **Undo** brings back the ratings from before any load.
- Navidrome only has whole stars. Plex half stars are rounded up or down, your choice. Going back to Plex, a half star that rounds to the same rating is kept.
- Tracks are matched by their path below the folder, then by album, disc, number and title. If more than one fits, the track is skipped and listed as unclear.
- Only track ratings: no albums, artists or favourites.
- Portable: a single exe, nothing to install. Servers, settings and undo files are in `%APPDATA%\Ratings Transporter`. Passwords are encrypted for your Windows user.
- Windows SmartScreen may warn the first time, because the exe is not signed: click **More info**, then **Run anyway**.

---

## Ελληνικά

<p align="center">
  <img src="assets/screenshot-el.png" alt="Στιγμιότυπο του Ratings Transporter">
</p>

> Vibe-coded: η εφαρμογή γράφτηκε με τη βοήθεια AI (Claude), με δική μου καθοδήγηση και δοκιμές.

Αποθηκεύει σε αρχείο τις βαθμολογίες των κομματιών ενός φακέλου από Plex ή
Navidrome και τις φορτώνει σε άλλον server: από Plex σε Navidrome, από
Navidrome σε Plex, ή ανάμεσα σε δύο ίδιους. Για Windows.

### Χρήση

1. Κατεβάστε το [RatingsTransporter.exe](https://github.com/TheoGal/ratings-transporter/releases/latest/download/RatingsTransporter.exe) από την [τελευταία έκδοση](https://github.com/TheoGal/ratings-transporter/releases/latest).
2. **Server**: προσθέστε τους server σας. Για το Plex πατήστε **Σύνδεση με Plex**.
3. **Εξαγωγή**: επιλέξτε server και φάκελο και αποθηκεύστε τις βαθμολογίες σε αρχείο.
4. **Φόρτωση**: το αρχείο που μόλις εξαγάγατε είναι ήδη εκεί, ή επιλέξτε άλλο. Επιλέξτε τον άλλο server και τον ίδιο φάκελο εκεί. Η **Προεπισκόπηση** δείχνει κάθε αλλαγή και η **Εφαρμογή** τις κάνει.

### Καλό να ξέρετε

- Δεν είναι συγχρονισμός. Αντιγράφει μία φορά, όταν πατήσετε Εφαρμογή.
- Κανονικά ο προορισμός καταλήγει με τις ίδιες βαθμολογίες με το αρχείο, οπότε όσα κομμάτια δεν έχουν βαθμό στο αρχείο **χάνουν τον βαθμό τους** στον προορισμό. Οι δύο επιλογές είναι στην καρτέλα Φόρτωση.
- Κομμάτια του προορισμού που δεν υπάρχουν στο αρχείο δεν πειράζονται ποτέ.
- Η **Αναίρεση** επαναφέρει τις βαθμολογίες πριν από οποιαδήποτε φόρτωση.
- Το Navidrome έχει μόνο ολόκληρα αστέρια. Τα μισά του Plex στρογγυλοποιούνται πάνω ή κάτω, όπως θέλετε. Στην επιστροφή προς το Plex, ένα μισό αστέρι που στρογγυλοποιείται στον ίδιο βαθμό μένει.
- Τα κομμάτια ταιριάζουν από τη διαδρομή τους μέσα στον φάκελο και μετά από άλμπουμ, δίσκο, αριθμό και τίτλο. Αν ταιριάζουν περισσότερα από ένα, το κομμάτι παραλείπεται και φαίνεται ως ασαφές.
- Μόνο βαθμολογίες κομματιών: όχι άλμπουμ, καλλιτέχνες ή αγαπημένα.
- Φορητή (portable): ένα μόνο exe, χωρίς εγκατάσταση. Οι server, οι ρυθμίσεις και τα αρχεία αναίρεσης είναι στο `%APPDATA%\Ratings Transporter`. Οι κωδικοί κρυπτογραφούνται για τον χρήστη σας στα Windows.
- Το Windows SmartScreen μπορεί να εμφανίσει προειδοποίηση την πρώτη φορά, γιατί το exe δεν είναι υπογεγραμμένο: πατήστε **Περισσότερες πληροφορίες** και μετά **Εκτέλεση οπωσδήποτε**.
