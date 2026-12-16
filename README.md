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

