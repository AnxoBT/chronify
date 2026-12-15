<p align="center">
  <img src="web/logo.png" width="112" alt="Chronify">
</p>

<h1 align="center">Chronify</h1>

<p align="center">
  <a href="https://github.com/AnxoBT/chronify/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/AnxoBT/chronify?style=flat-square&color=1ED760"></a>
  <a href="https://anxobt.github.io/chronify/"><img alt="Web" src="https://img.shields.io/badge/Web-iPhone%20·%20Mac%20·%20Linux-1ED760?style=flat-square&logo=googlechrome&logoColor=white"></a>
  <img alt="Windows" src="https://img.shields.io/badge/Windows-10%2B-0078D4?style=flat-square&logo=windows&logoColor=white">
  <img alt="Android 8.0+" src="https://img.shields.io/badge/Android-8.0%2B-34A853?style=flat-square&logo=android&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-stdlib_only-3776AB?style=flat-square&logo=python&logoColor=white">
  <a href="LICENSE"><img alt="License: GPL-3.0" src="https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square"></a>
</p>

<br>

<details open>
<summary><b>English</b></summary>

<br>

<p align="center">Three things for your Spotify music: <b>sort</b> your playlists by real release date, <b>create</b> new ones by genre and years, and see your <b>statistics</b>.</p>

<p align="center"><a href="https://anxobt.github.io/chronify/"><b>Open the web app</b></a> · <a href="https://github.com/AnxoBT/chronify/releases/latest"><b>Download</b></a> (Windows / Mac / Linux zip · Android APK)</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>📅 Sort</h3>
      Sorts your Spotify playlists by the date each song <b>really</b> came out (single included), not the date of the remaster or compilation you saved. It also checks that your playlists add up: duplicates, wrong era, live or remix versions.
    </td>
    <td width="33%" valign="top">
      <h3>➕ Create</h3>
      Builds new playlists from the playlists you pick (one, several or all), filtered by genre and/or era: years or decades (e.g. 80s rock). No duplicates, already sorted by real date. Save them to rebuild them later.
    </td>
    <td width="33%" valign="top">
      <h3>📊 Statistics</h3>
      Your music in numbers: world map of your artists, years and decades, top artists, genres, mood, tempo, albums, what you really listen to (from your Spotify data download) and your year in review as full-screen stories, with covers and music.
    </td>
  </tr>
</table>

> The interface is in English and Spanish: it follows your system language and can be changed in Settings.

<p align="center">
  <img src="docs/screenshots/en_summary.png" width="32%" alt="Sort: your playlists">
  <img src="docs/screenshots/en_checks.png" width="32%" alt="Sort: what doesn't add up">
  <img src="docs/screenshots/en_sort.png" width="32%" alt="Sort: each playlist">
</p>
<p align="center">
  <img src="docs/screenshots/en_dates.png" width="32%" alt="Sort: dates to review">
  <img src="docs/screenshots/en_create.png" width="32%" alt="Create playlist">
  <img src="docs/screenshots/en_lists.png" width="32%" alt="Settings: your playlists">
</p>
<p align="center">
  <img src="docs/screenshots/en_stats.png" width="32%" alt="Statistics: world map">
  <img src="docs/screenshots/en_year.png" width="32%" alt="Statistics: year in review">
  <img src="docs/screenshots/en_albums.png" width="32%" alt="Statistics: albums">
</p>
<p align="center">
  <img src="docs/screenshots/en_listens.png" width="32%" alt="Statistics: your listening">
</p>
<p align="center"><sub>Screenshots made with sample playlists and a sample listening history of well-known songs.</sub></p>

<details>
<summary><b>Animations (GIF)</b></summary>
<br>
<p align="center">
  <img src="docs/screenshots/en_tour.gif" width="49%" alt="Tour of the app (GIF)">
  <img src="docs/screenshots/en_stats_scroll.gif" width="49%" alt="Scrolling through the statistics">
</p>
<p align="center">
  <img src="docs/screenshots/en_year.gif" width="32%" alt="Your year in review as stories (GIF)">
</p>
</details>

### Features

- **Four tabs, one per job**: **Sort** (your playlists, what doesn't add up, each playlist with its status
  and button, dates to review), **Create**, **Statistics** and **Settings** (your playlists, sync, backup, history)
- **Sort by real date** any playlist: copy-paste a list into Spotify desktop, or (Premium) apply it through
  the Spotify API, which *moves* songs without deleting them, so your "date added" is kept
- **Checks**: duplicates, the same song saved twice from different editions, live versions, remixes,
  compilations and barely-played copies (with a button to swap them for the main one)
- **Your playlists** (optional, Settings): what each playlist is (general, part of the general one, era with its years,
  genre, ignore) and how it is sorted (in place, not at all, or into a new copy). Liked Songs is one more playlist. Suggestions and one-tap fixes ("add to…", "move to…")
- **Liked Songs** can't be reordered in Spotify, but you can get them sorted by real date into a new playlist (one tap)
- **Create playlist** from your songs by genre and/or years (e.g. 80s rock): pick the source playlists, genre families
  that unfold into subgenres, and a year range or decades. No duplicates, sorted by real date. Songs with no Spotify
  genre take it from your genre playlists. Save it to rebuild it later; saved ones sync between PC and phone
- **Dates**: proposals from MusicBrainz for songs without a verified date; you decide
- **Statistics**: map, years, decades, artists, solo/groups, genres, mood, tempo, keys, popularity,
  length, niche artists (ListenBrainz listeners), monthly evolution
- **Year in review**: what you added each year as full-screen stories (tap to go on, hold to pause): new artists,
  your genre, artist and song of the year, your albums, strongest month, new countries and genres, and your profile of the year.
  With real album covers and artist photos (from Spotify's public links, no account needed) and a 30-second clip of
  music on every screen (mute button on top). The last card can be saved as an image to share
- **Your listening**: import the free *Download your data* packages from Spotify (Account → Privacy) and see what you
  really play: hours per year, month, day and hour, top songs, artists and albums, longest streak, discoveries, what you
  skip, where you listen, podcasts apart, and how it compares with your playlists (played a lot but not saved, saved but
  never played). The three packages work (extended history, account data; the technical one is not used). Only what
  the statistics need is kept: never your IP, device, email or payments
- **History** with undo, **backup** and restore (also to move your data between devices)
- **Sync PC ↔ phone** over USB or **over Wi-Fi** at home: the device that connects finds the other one on its own and
  you only type a one-time code (everything encrypted). The newest
  Exportify zip goes to the other side, whichever device you imported it on
- **What's new**: after an update, a short summary of the changes ([CHANGELOG.en.md](CHANGELOG.en.md))
- Swipe left/right on the phone to change tab
- **Your data stays yours**: verified dates, artist countries and MusicBrainz lookups live only on your devices
  (and sync between them); nothing of it is in this repo or in the releases

### Where it runs

| Version | Devices | Install |
|---|---|---|
| **Web** | iPhone, iPad, Mac, Linux, Android, Windows (any modern browser) | Nothing: open [anxobt.github.io/chronify](https://anxobt.github.io/chronify/). On iPhone: Share → *Add to Home Screen* |
| **Desktop** | Windows 10+, macOS, Linux | `Chronify-vX.Y.Z.zip` → `Abrir Chronify.bat` (Windows) or `Abrir Chronify.command` (Mac/Linux). Needs Python 3.10+ (installed automatically on Windows) |
| **Android** | Android 8.0+ (arm64) | `Chronify-vX.Y.Z.apk` from the release |

All versions are the same app with the same features. The web version runs the same Python code inside your
browser ([Pyodide](https://pyodide.org)); the first visit downloads ~13 MB once (served from the same site, verified when it is built) and then it also works offline.
Your data stays on your device: in the browser (web), in the program folder (desktop) or in the app (Android).
Desktop and Android can be synced with a USB cable.

**Automatic updates on Android (optional)**: add it to [Obtainium](https://github.com/ImranR98/Obtainium)
and every new release installs straight from GitHub, without looking for the APK. The app also tells
you about new versions by itself.

<a href="https://apps.obtainium.imranr.dev/redirect?r=obtainium://add/https://github.com/AnxoBT/chronify"><img src="https://raw.githubusercontent.com/ImranR98/Obtainium/main/assets/graphics/badge_obtainium.png" height="48" alt="Get it on Obtainium"></a>

### Getting started

1. **Load your playlists**, either way:
   - **Exportify** (free, no Premium): [exportify.app](https://exportify.app) → *Export All* → zip → **Importar zip…**
     (on Windows it is picked up from Downloads automatically).
   - **Spotify API** (Premium): see below. Once connected, Chronify reads your playlists on start and only downloads
     the ones that changed.
2. **Ordenar** (Sort): each playlist in real-date order. With the API, **aplicar en Spotify**; without it, copy the
   list and paste it into the playlist in Spotify desktop (`Ctrl+A`, `Delete`, `Ctrl+V`).
3. Optional, **Ajustes → Tus listas**: tell Chronify what each playlist is to turn on the checks between them.

### Spotify accounts: Premium or not

| | Free account | Premium account |
|---|---|---|
| Load playlists (Exportify zip) | ✓ | ✓ |
| Checks, dates, statistics, history | ✓ | ✓ |
| Sort: copy and paste in Spotify desktop | ✓ (the "date added" becomes today) | ✓ |
| Sort/fix directly in Spotify, keeping "date added" | | ✓ |
| Read playlists without Exportify | | ✓ |
| Create playlist by genre and years | ✓ (copy the txt and paste it in Spotify desktop) | ✓ (created for you) |
| Create playlists, add or remove songs (duplicates, swap a version for the original) from the app | | ✓ |
| Popularity and other song data | ✓ (come in the Exportify zip) | ✓ |

Spotify only lets apps whose owner has Premium use its API (development mode, since February 2026), so each
person creates their own free Spotify app (5 minutes):

1. [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) → *Create app* (Web API).
2. Redirect URI: the one shown in Chronify → **Ajustes** (`http://127.0.0.1:8766/callback` on desktop/Android,
   `https://anxobt.github.io/chronify/` on the web; you can add both).
3. Paste its **Client ID** in Ajustes → **Conectar con Spotify** → **Probar en lista desechable** (a safety test on a
   throwaway playlist; sorting stays locked until it passes).

If your account can't use the API (no Premium, or not allowed in that app), Chronify says so clearly and
everything else keeps working with Exportify. Spotify blocks apps for 24 h after too many changes in a day, so
Chronify stops at 450 and offers **Seguir** (continue) the next day; a big, very unsorted playlist can take a
couple of days.

### Privacy

- No account, no server, no tracking. Chronify only talks to Spotify (your own app, and its public links for covers
  and photos), MusicBrainz, ListenBrainz, the iTunes search (30-second clips for the year in review) and GitHub
  (update check), straight from your device. Only song and artist ids or names are sent.
- Your listening history is imported on your device and only what the statistics need is kept (no IP, device, email
  or payments); the original zip is never stored.
- Your playlists, settings, corrections and Spotify session never leave your device. The backup zip contains
  them, so don't share it.
- Your dates, corrected countries and MusicBrainz lookups are not in the repo or the releases: only on your devices.
- The desktop/Android local server only answers the app itself: requests from other websites are refused, and on
  Android other apps need a secret key that changes every time the app starts.

### Compatibility

| Platform | Device | Status |
|---|---|---|
| Windows | Windows 11 | Tested daily |
| Android | vivo V2337, Android 16 | Tested daily, sorting in Spotify included |
| Web | Chromium (desktop and phone-size viewport, touch) | Tested: load, checks, sort, statistics, backup, MusicBrainz, cancel |
| Web | iPhone (Safari) | **Not tested on a real iPhone yet**: uses only features Safari supports (Web Workers, IndexedDB, WebAssembly) |
| macOS / Linux desktop | — | **Not tested yet** (plain Python + browser) |

Reports are welcome: [open an issue](https://github.com/AnxoBT/chronify/issues/new/choose) with the device, browser
or Android version, what you did and what happened.

### Build

Python 3.10+, standard library only.

```sh
python app.py                                   # desktop (own window; --navegador for a normal tab)
python -m unittest discover -s tests -t .       # tests (offline)
python -m tools.generar_web                     # web version in salida/web (python -m http.server -d salida/web)
cd android && ./gradlew assembleRelease         # Android APK (JDK 17 + Android SDK)
python -m tools.publicar                        # release: tests, APK, tag, zip, GitHub release
```

The web version is published to GitHub Pages by `.github/workflows/web.yml` on every release.

### How it works

- **Real date** = first release, single included (e.g. *TiK ToK*: single 2009, album 2010 → 2009). Remasters, live
  or re-recorded versions by the same artist take the original date; covers by other artists take their own.
- **Sorting** moves the fewest songs possible (n − longest increasing subsequence).
- **Artist country** = birthplace or where the band was formed (MusicBrainz, walking up to the country), with
  manual corrections in `artistas.json`.
- **Web version**: the same Python runs in a Web Worker with Pyodide; your data is saved in IndexedDB; a service
  worker makes it work offline and isolates the page so long tasks can be cancelled.

### Credits

[Pyodide](https://pyodide.org) (MPL-2.0) · map from [Natural Earth](https://www.naturalearthdata.com) (public domain) ·
dates and artists from [MusicBrainz](https://musicbrainz.org) (CC0) · listeners from
[ListenBrainz](https://listenbrainz.org) · 30-second clips from the iTunes Search API · playlist export by
[Exportify](https://exportify.app). Not affiliated with
Spotify.

### License

Copyright © 2026 AnxoBT. Licensed under the [GNU General Public License v3.0](LICENSE): you can
use, study, share and modify it, but anything you distribute that is based on this code must be
released under the same licence, with its source code.

</details>

<details>
<summary><b>Español</b></summary>

<br>

<p align="center">Tres cosas para tu música de Spotify: <b>ordenar</b> tus listas por fecha real, <b>crear</b> listas nuevas por género y años, y ver tus <b>estadísticas</b>.</p>

<p align="center"><a href="https://anxobt.github.io/chronify/"><b>Abrir la web</b></a> · <a href="https://github.com/AnxoBT/chronify/releases/latest"><b>Descargar</b></a> (zip de Windows / Mac / Linux · APK de Android)</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>📅 Ordenar</h3>
      Ordena tus listas de Spotify por la fecha en que <b>de verdad</b> salió cada canción (incluido el single), no la del remaster o recopilatorio que guardaste. Además comprueba que tus listas cuadran: repetidas, época equivocada, directos o remixes.
    </td>
    <td width="33%" valign="top">
      <h3>➕ Crear</h3>
      Crea listas nuevas a partir de las listas que elijas (una, varias o todas), filtrando por género y/o época: años o décadas (p. ej. rock de los 80). Sin repetidas y ya ordenadas por fecha real. Guárdalas para rehacerlas cuando quieras.
    </td>
    <td width="33%" valign="top">
      <h3>📊 Estadísticas</h3>
      Tu música en cifras: mapa del mundo de tus artistas, años y décadas, artistas, géneros, ánimo, ritmo, discos, lo que escuchas de verdad (con los datos que te da Spotify) y el resumen de tu año en historias a pantalla completa, con portadas y música.
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/es_summary.png" width="32%" alt="Ordenar: tus listas">
  <img src="docs/screenshots/es_checks.png" width="32%" alt="Ordenar: lo que no cuadra">
  <img src="docs/screenshots/es_sort.png" width="32%" alt="Ordenar: cada lista">
</p>
<p align="center">
  <img src="docs/screenshots/es_dates.png" width="32%" alt="Ordenar: fechas por revisar">
  <img src="docs/screenshots/es_create.png" width="32%" alt="Crear lista">
  <img src="docs/screenshots/es_lists.png" width="32%" alt="Ajustes: tus listas">
</p>
<p align="center">
  <img src="docs/screenshots/es_stats.png" width="32%" alt="Estadísticas: mapa del mundo">
  <img src="docs/screenshots/es_year.png" width="32%" alt="Estadísticas: resumen del año">
  <img src="docs/screenshots/es_albums.png" width="32%" alt="Estadísticas: discos">
</p>
<p align="center">
  <img src="docs/screenshots/es_listens.png" width="32%" alt="Estadísticas: tus escuchas">
</p>
<p align="center"><sub>Capturas hechas con listas y un historial de escuchas de ejemplo con canciones conocidas.</sub></p>

<details>
<summary><b>Animaciones (GIF)</b></summary>
<br>
<p align="center">
  <img src="docs/screenshots/es_tour.gif" width="49%" alt="Recorrido por la app (GIF)">
  <img src="docs/screenshots/es_stats_scroll.gif" width="49%" alt="Recorrido por las estadísticas">
</p>
<p align="center">
  <img src="docs/screenshots/es_year.gif" width="32%" alt="El resumen de tu año en historias (GIF)">
</p>
</details>

### Funciones

- **Cuatro pestañas, una por función**: **Ordenar** (tus listas, lo que no cuadra, cada lista con su estado y su
  botón, fechas por revisar), **Crear**, **Estadísticas** y **Ajustes** (tus listas, sincronizar, copia, historial)
- **Ordenar por fecha real** cualquier lista: copiar y pegar en Spotify del PC o (Premium) aplicarlo por la API de
  Spotify, que *mueve* las canciones sin borrarlas y conserva la fecha en que las añadiste
- **Comprobaciones**: repetidas, la misma canción guardada dos veces de ediciones distintas, directos, remixes,
  recopilatorios y copias poco escuchadas (con botón para cambiarlas por la principal)
- **Tus listas** (opcional, en Ajustes): qué es cada lista (general, parte de la general, época con sus años, género,
  ignorar) y cómo se ordena (en su sitio, no, o en una copia nueva). Canciones que te gustan es una lista más. Sugerencias y arreglos con un toque ("añadir a…", "mover a…")
- **Canciones que te gustan**: Spotify no deja reordenarlas, pero puedes tenerlas ordenadas por fecha real en una lista nueva (un toque)
- **Crear lista** con tus canciones por género y/o años (p. ej. rock de los 80): eliges de qué listas salen, familias de
  géneros que se despliegan en subgéneros y un rango de años o décadas. Sin duplicados y por fecha real. Las canciones
  sin género de Spotify lo toman de tus listas de género. Guárdala para rehacerla luego; las guardadas se sincronizan
  entre el PC y el móvil
- **Fechas**: propuestas de MusicBrainz para canciones sin fecha verificada; decides tú
- **Estadísticas**: mapa, años, décadas, artistas, solistas/grupos, géneros, ánimo, ritmo, tonalidades, popularidad,
  duración, artistas de nicho (oyentes en ListenBrainz), evolución mensual
- **Resumen del año**: lo que añadiste cada año en historias a pantalla completa (toca para avanzar, mantén pulsado
  para pausar): artistas nuevos, tu género, artista y canción del año, tus discos, tu mes más fuerte, países y géneros
  nuevos y tu perfil del año. Con portadas de discos y fotos de artistas reales (de los enlaces públicos de Spotify, sin
  cuenta) y un fragmento de 30 s de música en cada pantalla (botón para quitarla arriba). El cartel final se guarda como
  imagen para compartir
- **Tus escuchas**: importa los paquetes gratis de *Descargar tus datos* de Spotify (Cuenta → Privacidad) y verás lo que
  escuchas de verdad: horas por año, mes, día y hora, canciones, artistas y discos que más escuchas, racha más larga,
  descubrimientos, lo que más saltas, dónde escuchas, podcasts aparte y el cruce con tus listas (lo que escuchas mucho y
  no tienes, lo que tienes y nunca suena). Sirven los tres paquetes (historial ampliado, datos de la cuenta; el técnico no
  se usa). Solo se guarda lo necesario: nunca tu IP, tu dispositivo, tu correo ni tus pagos
- **Historial** con deshacer, **copia de seguridad** y restaurar (también para pasar tus datos de un dispositivo a otro)
- **Sincronizar PC ↔ móvil** por USB o **por Wi-Fi** en casa: el que conecta encuentra solo al otro y basta con un
  código de un solo uso (todo cifrado). El zip
  de Exportify más nuevo pasa al otro lado, lo hayas importado en el dispositivo que sea
- **Novedades**: tras actualizar, un resumen corto de los cambios ([CHANGELOG.md](CHANGELOG.md))
- En el móvil, desliza a izquierda o derecha para cambiar de pestaña
- **Tus datos son tuyos**: las fechas verificadas, los países de los artistas y lo buscado en MusicBrainz están solo en
  tus dispositivos (y se sincronizan entre ellos); nada de eso va en el repo ni en las versiones

### Dónde funciona

| Versión | Dispositivos | Instalación |
|---|---|---|
| **Web** | iPhone, iPad, Mac, Linux, Android, Windows (cualquier navegador actual) | Nada: abre [anxobt.github.io/chronify](https://anxobt.github.io/chronify/). En iPhone: Compartir → *Añadir a pantalla de inicio* |
| **Escritorio** | Windows 10+, macOS, Linux | `Chronify-vX.Y.Z.zip` → `Abrir Chronify.bat` (Windows) o `Abrir Chronify.command` (Mac/Linux). Necesita Python 3.10+ (en Windows se instala solo) |
| **Android** | Android 8.0+ (arm64) | `Chronify-vX.Y.Z.apk` de la release |

Todas son la misma app con las mismas funciones. La web ejecuta el mismo código Python dentro del navegador
([Pyodide](https://pyodide.org)); la primera vez descarga ~13 MB (desde la propia web, verificados al generarla) y después funciona también sin conexión. Tus datos se
quedan en tu dispositivo: en el navegador (web), en la carpeta del programa (escritorio) o en la app (Android). El PC
y el móvil Android se sincronizan por cable USB.

**Actualizaciones automáticas en Android (opcional)**: añádela a [Obtainium](https://github.com/ImranR98/Obtainium)
y cada versión nueva se instala directamente desde GitHub, sin buscar el APK. La app también avisa
por sí sola cuando hay versión nueva.

<a href="https://apps.obtainium.imranr.dev/redirect?r=obtainium://add/https://github.com/AnxoBT/chronify"><img src="https://raw.githubusercontent.com/ImranR98/Obtainium/main/assets/graphics/badge_obtainium.png" height="48" alt="Consíguela en Obtainium"></a>

### Primeros pasos

1. **Carga tus listas**, de una de estas formas:
   - **Exportify** (gratis, sin Premium): [exportify.app](https://exportify.app) → *Export All* → zip → **Importar zip…**
     (en Windows se coge solo de Descargas).
   - **API de Spotify** (Premium): ver abajo. Una vez conectada, Chronify lee tus listas al abrirse y solo descarga
     las que han cambiado.
2. **Ordenar**: cada lista por fecha real. Con la API, **aplicar en Spotify**; sin ella, copia la lista y pégala en la
   lista de Spotify del PC (`Ctrl+A`, `Supr`, `Ctrl+V`).
3. Opcional, **Ajustes → Tus listas**: dile qué es cada lista para activar las comprobaciones entre listas.

### Cuentas de Spotify: con Premium o sin él

| | Cuenta gratis | Cuenta Premium |
|---|---|---|
| Cargar listas (zip de Exportify) | ✓ | ✓ |
| Comprobaciones, fechas, estadísticas, historial | ✓ | ✓ |
| Ordenar copiando y pegando en Spotify del PC | ✓ (la fecha de añadido pasa a ser hoy) | ✓ |
| Ordenar y arreglar directamente en Spotify, conservando la fecha de añadido | | ✓ |
| Leer las listas sin Exportify | | ✓ |
| Crear lista por género y años | ✓ (copias el txt y lo pegas en Spotify del PC) | ✓ (se crea sola) |
| Crear listas, añadir o quitar canciones (repetidas, cambiar una versión por la original) desde la app | | ✓ |
| Popularidad y demás datos de cada canción | ✓ (vienen en el zip de Exportify) | ✓ |

Spotify solo deja usar su API a apps cuyo dueño tiene Premium (modo desarrollo, desde febrero de 2026), así que cada
persona crea su propia app de Spotify, gratis (5 minutos):

1. [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) → *Create app* (Web API).
2. Redirect URI: la que enseña Chronify en **Ajustes** (`http://127.0.0.1:8766/callback` en escritorio/Android,
   `https://anxobt.github.io/chronify/` en la web; puedes poner las dos).
3. Pega su **Client ID** en Ajustes → **Conectar con Spotify** → **Probar en lista desechable** (una prueba de
   seguridad en una lista desechable; hasta que no da OK no se deja ordenar).

Si tu cuenta no puede usar la API (sin Premium o no autorizada en esa app), Chronify lo explica y todo lo demás sigue
funcionando con Exportify. Spotify bloquea 24 h a las apps que hacen demasiados cambios en un día, así que Chronify se
para en 450 y ofrece **Seguir** al día siguiente; una lista grande muy desordenada puede tardar un par de días.

### Privacidad

- Sin cuentas, sin servidor, sin seguimiento. Chronify solo habla con Spotify (tu propia app y sus enlaces públicos
  para portadas y fotos), MusicBrainz, ListenBrainz, la búsqueda de iTunes (fragmentos de 30 s del resumen del año) y
  GitHub (para avisar de versiones nuevas), directamente desde tu dispositivo. Solo se mandan ids o nombres de
  canciones y artistas.
- Tu historial de escuchas se importa en tu dispositivo y solo se guarda lo necesario para las estadísticas (sin IP,
  dispositivo, correo ni pagos); el zip original no se guarda nunca.
- Tus listas, ajustes, correcciones y sesión de Spotify no salen de tu dispositivo. La copia de seguridad los
  contiene: no la compartas.
- Tus fechas, países corregidos y búsquedas de MusicBrainz no van en el repo ni en las versiones: solo en tus dispositivos.
- El servidor local del PC y de Android solo atiende a la propia app: rechaza peticiones de otras webs y, en Android,
  otras apps necesitan una clave secreta que cambia cada vez que se abre la app.

### Compatibilidad

| Plataforma | Dispositivo | Estado |
|---|---|---|
| Windows | Windows 11 | Probado a diario |
| Android | vivo V2337, Android 16 | Probado a diario, incluido ordenar en Spotify |
| Web | Chromium (escritorio y tamaño de móvil, táctil) | Probado: cargar, comprobaciones, ordenar, estadísticas, copia, MusicBrainz, cancelar |
| Web | iPhone (Safari) | **Aún sin probar en un iPhone real**: solo usa funciones que Safari tiene (Web Workers, IndexedDB, WebAssembly) |
| Escritorio macOS / Linux | — | **Aún sin probar** (Python normal + navegador) |

Se agradecen los avisos: [abre una incidencia](https://github.com/AnxoBT/chronify/issues/new/choose) con el
dispositivo, navegador o versión de Android, qué hiciste y qué pasó.

### Compilar

Python 3.10+, solo librería estándar.

```sh
python app.py                                   # escritorio (ventana propia; --navegador para una pestaña normal)
python -m unittest discover -s tests -t .       # tests (sin red)
python -m tools.generar_web                     # versión web en salida/web (python -m http.server -d salida/web)
cd android && ./gradlew assembleRelease         # APK de Android (JDK 17 + Android SDK)
python -m tools.publicar                        # release: tests, APK, tag, zip, release de GitHub
```

La web se publica en GitHub Pages con `.github/workflows/web.yml` en cada release.

### Cómo funciona

- **Fecha real** = primera publicación, incluido el single (p. ej. *TiK ToK*: single 2009, álbum 2010 → 2009).
  Remasters, directos o regrabaciones del mismo artista llevan la fecha original; las versiones de otros artistas, la suya.
- **Ordenar** mueve el mínimo de canciones posible (n − subsecuencia creciente más larga).
- **País del artista** = lugar de nacimiento o de formación del grupo (MusicBrainz, subiendo hasta el país), con
  correcciones a mano en `artistas.json`.
- **Versión web**: el mismo Python en un Web Worker con Pyodide; tus datos en IndexedDB; un service worker hace que
  funcione sin conexión y aísla la página para poder cancelar las tareas largas.

### Créditos

[Pyodide](https://pyodide.org) (MPL-2.0) · mapa de [Natural Earth](https://www.naturalearthdata.com) (dominio público) ·
fechas y artistas de [MusicBrainz](https://musicbrainz.org) (CC0) · oyentes de [ListenBrainz](https://listenbrainz.org) ·
fragmentos de 30 s de la búsqueda de iTunes · exportación de listas con [Exportify](https://exportify.app). Sin relación con Spotify.

### Licencia

Copyright © 2026 AnxoBT. Con licencia [GNU General Public License v3.0](LICENSE): puedes usarla,
estudiarla, compartirla y modificarla, pero lo que distribuyas basado en este código tiene que
publicarse con la misma licencia y con su código fuente.

</details>
