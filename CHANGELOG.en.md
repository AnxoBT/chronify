# Changelog

English version of `CHANGELOG.md` (shown in the app's "What's new" window when the interface is in English).

## v1.6.0 — 2026-12-15

- **Four tabs, one per feature**: **Sort** (your playlists, what doesn't add up, each playlist with its status and
  its button, and dates to review), **Create**, **Statistics** and **Settings** (with the history inside).
- **Easier sync**: a single box in Settings. Choose how (phone by cable, another device over Wi-Fi or a backup) and
  only the steps for this device show up. Over Wi-Fi you no longer type the address: the connecting device finds the
  receiving one on your network and the code is enough (if your network doesn't allow it, it asks for the address).
  The result looks the same by cable and over Wi-Fi: what was received and what was sent.
- **Clearer playlists setup**: what each playlist is, with general names (general, part of the general one, era,
  genre, ignore), and how it's sorted (in place, no, or in a new copy). **Liked Songs is one more playlist**: it can
  be the general one, part of it or a genre; since Spotify doesn't let you reorder it, it's sorted in a copy. Any
  playlist can be sorted in a copy. Your previous setup stays exactly as it was.
- Create playlist uses all your playlists by default (Liked Songs too).
- Shorter Settings: technical bits go in **Advanced**, version and guide in **About**, the Spotify account folded
  while it's not connected, and explanations under “ⓘ How it works”. Restoring a backup warns that it replaces your data.
- New look: a card for each playlist, a single main button per screen, empty states that take you to what's missing
  and, on the phone, bigger buttons and rows that scroll sideways. The start guide has a new step: “Sync your devices”.
- **Refreshed year in review**: real album covers and artist photos (no account or Premium: they come from Spotify's
  public link preview and are saved so they aren't fetched again; offline you see initials), a blurred cover as the
  background and a visual for every screen: your artist of the year, your albums as a mosaic, a ring of days, months
  and decades as columns with their covers, genres as bubbles, a map with the new countries, your profile with its
  icon and a final card you can save as an image to share. The web version shows covers; artist photos only on PC and phone.
- **With music**: every screen of the year in review plays its song (a 30-second preview, no account needed): your song
  of the year, your top artist's best-known song, one from your top album… It fades when you move to the next screen,
  pauses when you hold, close or leave the app, and the 🔊/🔇 button at the top mutes it (remembered).
- On the phone all the photos of the year in review now show up: an image that failed because of the network is no
  longer left without a photo forever (it is retried a bit later or next time) and, when syncing, a photo the other
  device has wins over a "not available". The artist of the month photo shows up too.
- **Your listening** (new in Statistics): import the data Spotify gives you for free (Account → Privacy → Download
  your data) with “Import zip…” or, on the PC, by leaving it in Downloads, and you'll see what you really listen to:
  hours by year, month, day and time, the songs, artists and albums you play most (by plays or by time), longest
  streak, discoveries, what you skip most, where you listen, the most repeated in a day, podcasts apart, and how it
  matches your playlists: what you play a lot and don't have, and what you have and never play. All three packages
  work: the extended history (your whole life on Spotify), the account data (last year, your library, how Spotify sees
  you for each artist and what you search for most) and the technical info, which isn't used. Only what the statistics
  need is kept: never your IP, your device, your email or your payments. It's included in backups and sync.

## v1.5.2 — 2026-12-14

- **Your data stays yours**: verified dates, corrected countries and MusicBrainz lookups are no longer in the
  repository or the releases (APK, zip, web). They stay on your devices and move when you sync.
- Updating keeps your dates and artists, also if you run Chronify from git.

## v1.5.1 — 2026-12-14

- **Syncing by cable** now also brings the phone's Exportify zip to the PC when it is newer (before it only went
  from the PC to the phone; Wi-Fi already worked both ways).

## v1.5.0 — 2026-12-11

- **Year in review**: what you added to your playlists each year, as full-screen stories (tap to go on, hold to
  pause): new songs and artists, your genre and artist of the year, your strongest month, the day you added the
  most, your song of the year, new countries and genres, time travel and your profile of the year (explorer, loyal,
  eclectic, nostalgic or always up to date).
- In Statistics, «How your collection changes» with each month: the artist you added most and the best-known song.
- On the phone, the back button closes the review without leaving the app.

## v1.4.2 — 2026-12-09

- **Statistics by topic**: cards are grouped (when your music is from, who and where from, how it sounds, popularity
  and genres, your albums, when you add it), with similar ones side by side and no gaps in the rows.
- Spotify genres take the full width in two columns, easier to read.

## v1.4.1 — 2026-12-03

- **Create playlist on the phone**: the phone can't paste songs into Spotify, so save the playlist with "save for later"
  and sync with the PC (cable or Wi-Fi): it shows up there in Your saved playlists with a button to copy the txt. Saved
  playlists (and the ones you forget) move between PC and phone when you sync.

## v1.4.0 — 2026-12-03

- **Create playlist** (new tab): make a playlist from your songs by choosing which playlists they come from, the genres
  and the years, for example 80s rock. Genres are grouped into families (Rock, Pop, Metal, Rap…) that unfold into their
  subgenres, with a search box; years are picked with a range or by tapping decades. Each song goes in only once even if
  it has several genres, is in several playlists or you have two copies, and the playlist comes sorted by real date.
- Songs with no Spotify genre count with the genre of your genre playlists (Settings → Your playlists): if a playlist
  is almost all rock, its songs with no genre count as rock too. Your genre playlists can also be ticked as they are.
- With Spotify connected it is created for you as a private playlist; otherwise copy or download the txt and paste it.
  You can save it to create it again later with your new songs.

## v1.3.0 — 2026-11-17

- **How close you are to completing each album**: the card of albums you have part of shows the percentage and how many
  songs you have out of how many (e.g. "75 % · 6/8"), closest to complete first, and on hover how many are missing.
  Albums at 100 % are in their own list.
- New fun fact: how much of each album you have, on average.
- Fixed: on Windows, opening Statistics while albums were being looked up on MusicBrainz could fail for a moment.

## v1.2.0 — 2026-11-17

- **Your albums** in Statistics: the albums you have the most songs from, the ones you have most of (and the complete
  ones), the longest and shortest albums (by length and by number of songs), albums by decade, artists with the most
  albums and fun facts (albums you have only one song from, the oldest and newest album, how many of your songs come
  from singles or EPs). Each album's total songs and length come from MusicBrainz (free, no account) with the **Search
  MusicBrainz for albums** button: it takes about 2 seconds per album, you can stop it any time and what's found shows
  up right away. Albums already looked up aren't searched again.

## v1.1.1 — 2026-11-17

- The "Liked Songs · by date" playlist is renamed on Spotify when you change the app's language, and the playlists
  Chronify creates don't count in Statistics even if you rename them or an old zip has their previous name.
- Creating playlists on Spotify only uses the alternative method when the normal one isn't available; session, rate
  limit and Spotify server errors are reported as they are.
- More messages translated into English (sync and Wi-Fi errors, song counter).
- Security: a policy to report problems privately and automatic dependency alerts.

## v1.1.0 — 2026-11-16

- **Right version**: in Checks, live, remixed, compilation and reissued songs show the original album (from MusicBrainz,
  free and without an account) and, if you read through the API, that version on Spotify, with buttons to listen to it
  and swap it in all your playlists (same position and date). Without the API, a link to search for it on Spotify.
  Songs already looked up aren't searched again.
- **Songs no longer on Spotify** (greyed out): new warning in Checks (when reading through the API). If Spotify
  replaced your copy with another that plays, yours is still recognised.
- Song links open the **Spotify desktop app** if you have it installed.
- "Same song twice" also detects titles with the alternative name in brackets
  (e.g. *Bang A Gong (Get It On)* and *Get It On*).

## v1.0.1 — 2026-11-13

- When you fix an artist's country in Statistics, the map and rankings update by themselves (without leaving the tab
  or losing your place). Marking a date as correct now also updates Checks and Summary.
- The "Liked Songs · by date" playlist is created with its name in the app's language and is no longer counted as
  another playlist (it doesn't duplicate songs in Statistics or Checks).
- Ignored playlists are recognised even if the Exportify CSV name has underscores or no accents.
- Creating playlists in Spotify only falls back to the old method if the new one doesn't exist.

## v1.0.0 — 2026-11-13

First public release.

- **Sync over Wi-Fi** (Settings), at home and without a cable: one device waits and shows its address and a code, and
  the other connects. It does the same as over USB: merges both devices' data both ways, passes the newer Exportify
  zip and the new app version to the phone. Everything is encrypted with the code, which only works once and for 2
  minutes.
- **What's new after updating**: the first time you open Chronify after an update, a window sums up what changed
  since your version.
- **Welcome guide**: four steps the first time you open Chronify on each device, with a language picker; you can see
  it again in Settings.
- **Sort by real date** any Spotify playlist: copy and paste into Spotify on the PC or (with Premium) apply it through
  the API, which *moves* the songs without deleting them and keeps the date you added them.
- **Checks**: duplicates, the same song from different editions, live versions, remixes, compilations and barely
  played copies, with a button to swap them for the main one.
- **Your playlists**: a mix made of other playlists, eras, genres, fixed or ignored playlists, with suggestions and
  one-tap fixes. **Liked Songs** sorted by date into a new playlist.
- **Dates** proposed by MusicBrainz for songs without a verified date, and **shared knowledge** (dates and countries)
  that comes with every version; what you correct always wins.
- **Statistics**: map, years, decades, artists, genres, mood, tempo, keys, popularity, niche artists, "your year" and
  monthly evolution.
- **History** with undo, **backup** and PC ↔ phone sync over USB.
- On **Windows, macOS and Linux** (Python), **Android** and in the **browser** (iPhone too), in Spanish and English,
  with a welcome screen and new-version notices.
