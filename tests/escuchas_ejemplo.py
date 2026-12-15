"""Historial de escuchas de Spotify inventado (formato «Historial de reproducción ampliado»), para tests y pruebas sin
datos reales: canciones famosas, fechas repartidas en varios años, saltos, podcasts, un audiolibro, filas vacías, un
archivo de vídeo (se ignora) y los campos que Chronify debe descartar (IP, user agent, incógnito…).
Además, los otros dos paquetes de «Descargar tus datos»: cuenta (zip_cuenta) y técnico (zip_tecnico).
Uso: python -m tests.escuchas_ejemplo salida/my_spotify_data.zip  (crea también «(1)» cuenta y «(2)» técnico)
"""
import io
import json
import random
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

IP = "203.0.113.77"  # rango de documentación (RFC 5737): nunca debe acabar guardado
UA = "unknown-agent/1.0 (privado; NoGuardar)"

# (id inventado de 22 caracteres, canción, artista, disco, peso) — los pesos hacen que haya favoritas claras
CANCIONES = [
    ("ej0BohemianRhapsody000", "Bohemian Rhapsody", "Queen", "A Night at the Opera", 9),
    ("ej0BillieJean000000000", "Billie Jean", "Michael Jackson", "Thriller", 7),
    ("ej0SmellsLikeTeen00000", "Smells Like Teen Spirit", "Nirvana", "Nevermind", 5),
    ("ej0Imagine000000000000", "Imagine", "John Lennon", "Imagine", 3),
    ("ej0RollingInTheDeep000", "Rolling in the Deep", "Adele", "21", 6),
    ("ej0BlindingLights00000", "Blinding Lights", "The Weeknd", "After Hours", 8),
    ("ej0Despacito0000000000", "Despacito", "Luis Fonsi", "VIDA", 4),
    ("ej0HeyJude000000000000", "Hey Jude", "The Beatles", "Hey Jude", 3),
    ("ej0LikeARollingStone00", "Like a Rolling Stone", "Bob Dylan", "Highway 61 Revisited", 2),
    ("ej0HotelCalifornia0000", "Hotel California", "Eagles", "Hotel California", 3),
    ("ej0BadGuy0000000000000", "bad guy", "Billie Eilish", "WHEN WE ALL FALL ASLEEP, WHERE DO WE GO?", 5),
    ("ej0ShapeOfYou000000000", "Shape of You", "Ed Sheeran", "÷", 2),
    ("ej0Macarena00000000000", "Macarena", "Los del Río", "A mí me gusta", 1),
    ("ej0Flowers000000000000", "Flowers", "Miley Cyrus", "Endless Summer Vacation", 4),
]
SALTADA = "ej0Macarena00000000000"  # la que siempre se salta
PLATAFORMAS = ["Android OS 13 API 33 (samsung, SM-G991B)", "Windows 10 (10.0.19045; x64)", "iOS 17.1 (iPhone15,2)",
               "web_player windows 10;chrome 120.0;desktop", "Partner google cast_tv;Chromecast"]


def _fila(ts, ms, **extra):
    base = {"ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "platform": "", "ms_played": ms, "conn_country": "ES",
            "ip_addr": IP, "user_agent_decrypted": UA, "master_metadata_track_name": None,
            "master_metadata_album_artist_name": None, "master_metadata_album_album_name": None,
            "spotify_track_uri": None, "episode_name": None, "episode_show_name": None, "spotify_episode_uri": None,
            "audiobook_title": None, "audiobook_uri": None, "audiobook_chapter_uri": None, "audiobook_chapter_title": None,
            "reason_start": "trackdone", "reason_end": "trackdone", "shuffle": False, "skipped": False, "offline": False,
            "offline_timestamp": 1700000000, "incognito_mode": False}
    base.update(extra)
    return base


def filas(semilla=7, desde=datetime(2022, 3, 1, tzinfo=timezone.utc), dias=1000):
    """Lista de filas del historial ampliado, ordenadas por hora."""
    rnd = random.Random(semilla)
    pesos = [c[4] for c in CANCIONES]
    out = []
    for d in range(dias):
        if rnd.random() < 0.18:
            continue  # días sin escuchar (para que las rachas no sean todo el periodo)
        dia = desde + timedelta(days=d)
        for _ in range(rnd.randint(2, 14)):
            ts = dia + timedelta(hours=rnd.choice([8, 9, 13, 18, 19, 20, 21, 22, 23]), minutes=rnd.randint(0, 59),
                                 seconds=rnd.randint(0, 59))
            tid, titulo, artista, disco, _ = rnd.choices(CANCIONES, pesos)[0]
            saltada = tid == SALTADA or rnd.random() < 0.08
            out.append(_fila(ts, rnd.randint(2000, 20000) if saltada else rnd.randint(150000, 260000),
                             platform=rnd.choice(PLATAFORMAS), master_metadata_track_name=titulo,
                             master_metadata_album_artist_name=artista, master_metadata_album_album_name=disco,
                             spotify_track_uri=f"spotify:track:{tid}", reason_start=rnd.choice(["clickrow", "trackdone", "fwdbtn"]),
                             reason_end="fwdbtn" if saltada else "trackdone", skipped=saltada, shuffle=rnd.random() < 0.4,
                             offline=rnd.random() < 0.05, incognito_mode=rnd.random() < 0.02,
                             conn_country=rnd.choice(["ES", "ES", "ES", "PT", "FR"])))
        if d % 9 == 0:  # podcast
            out.append(_fila(dia + timedelta(hours=7, minutes=30), 1_800_000, platform=PLATAFORMAS[0],
                             episode_name=f"Episodio {d}", episode_show_name="Podcast de prueba",
                             spotify_episode_uri="spotify:episode:ej0Episodio" + f"{d:011d}"))
        if d % 50 == 0:  # audiolibro y fila vacía (Spotify las deja)
            out.append(_fila(dia + timedelta(hours=6), 900_000, audiobook_title="Libro de prueba",
                             audiobook_uri="spotify:audiobook:ej0Libro000000000000000",
                             audiobook_chapter_uri="spotify:chapter:ej0Capitulo00000000000",
                             audiobook_chapter_title="Capítulo 1"))
            out.append(_fila(dia + timedelta(hours=5), 0))
    out.sort(key=lambda r: r["ts"])
    return out


def zip_ampliado(semilla=7, **kw):
    """Bytes de un my_spotify_data.zip con el historial partido por años como lo da Spotify."""
    fs = filas(semilla, **kw)
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        carpeta = "Spotify Extended Streaming History/"
        for i in range(0, len(fs), 4000):
            trozo = fs[i:i + 4000]
            n = f"Streaming_History_Audio_{trozo[0]['ts'][:4]}-{trozo[-1]['ts'][:4]}_{i // 4000}.json"
            z.writestr(carpeta + n, json.dumps(trozo))
        z.writestr(carpeta + "Streaming_History_Video_2023.json", json.dumps([_fila(datetime(2023, 1, 1, tzinfo=timezone.utc), 5000)]))
        z.writestr(carpeta + "ReadMeFirst_ExtendedStreamingHistory.pdf", b"%PDF-1.4")
    return b.getvalue()


def reducido(semilla=8):
    """Filas del historial «normal» de un año (StreamingHistory_music_0.json)."""
    rnd = random.Random(semilla)
    out = []
    t = datetime(2024, 12, 1, tzinfo=timezone.utc)
    for i in range(300):
        _, titulo, artista, _, _ = rnd.choice(CANCIONES)
        t += timedelta(minutes=rnd.randint(4, 600))
        out.append({"endTime": t.strftime("%Y-%m-%d %H:%M"), "artistName": artista, "trackName": titulo,
                    "msPlayed": rnd.randint(1000, 240000)})
    return out


EMAIL = "persona.inventada@example.com"  # datos sensibles inventados que nunca deben leerse ni guardarse
TARJETA = "4111 1111 1111 1111"


def zip_cuenta(semilla=8):
    """Paquete «Datos de la cuenta» (Spotify Account Data): historial de un año, biblioteca, Marquee, búsquedas y los
    archivos personales que Chronify no debe abrir (Userdata, Identity, Payments, Inferences…)."""
    c = "Spotify Account Data/"
    rnd = random.Random(semilla)
    archivos = {
        "StreamingHistory_music_0.json": reducido(semilla),
        "StreamingHistory_podcast_0.json": [{"endTime": "2024-12-03 08:00", "podcastName": "Podcast de prueba",
                                             "episodeName": "Episodio corto", "msPlayed": 600000}],
        "YourLibrary.json": {
            "tracks": [{"artist": a, "album": d, "track": t, "uri": f"spotify:track:{i}"} for i, t, a, d, _ in CANCIONES[:8]]
            + [{"artist": "Nadie", "album": "Nada", "track": "Guardada y nunca oída", "uri": "spotify:track:ej0GuardadaNunca000000"}],
            "albums": [{"artist": "Queen", "album": "A Night at the Opera", "uri": "spotify:album:ej0Album00000000000000"}],
            "shows": [], "episodes": [], "bannedTracks": [], "other": [],
            "artists": [{"name": "Queen", "uri": "spotify:artist:ej0Queen0000000000000"},
                        {"name": "Artista seguido sin escuchar", "uri": "spotify:artist:ej0Nadie0000000000000"}]},
        "Marquee.json": [{"artistName": "Queen", "segment": "Super Listeners"},
                         {"artistName": "The Weeknd", "segment": "Moderate Listeners"},
                         {"artistName": "Bob Dylan", "segment": "Light Listeners"},
                         {"artistName": "Eagles", "segment": "Previously Active Listeners"}],
        "SearchQueries.json": [{"platform": "ANDROID", "searchTime": "2024-12-01T10:00:00.000Z[UTC]",
                                "searchQuery": rnd.choice(["queen", "Queen ", "the weeknd", "adele"]),
                                "searchInteractionURIs": ["spotify:track:ej0BohemianRhapsody000"]} for _ in range(40)],
        "Playlist1.json": {"playlists": [{"name": "Lista inventada", "lastModifiedDate": "2024-12-01", "items": [
            {"track": {"trackName": "Imagine", "artistName": "John Lennon", "albumName": "Imagine",
                       "trackUri": "spotify:track:ej0Imagine000000000000"}, "addedDate": "2024-01-01"}]}]},
        "Userdata.json": {"username": "persona_inventada", "email": EMAIL, "country": "ES", "birthdate": "1990-01-01",
                          "gender": "neutral", "postalCode": "28000", "mobileNumber": "+34600000000"},
        "Identity.json": {"displayName": "Persona Inventada", "imageUrl": "https://example.com/yo.jpg"},
        "Payments.json": {"payment_method": "card", "card_number": TARJETA},
        "Inferences.json": {"inferences": ["1P_Custom_Inferido_NoGuardar"]},
        "Follow.json": {"followerCount": 3, "followingUsersCount": 2, "dismissingUsersCount": 0},
    }
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in archivos.items():
            z.writestr(c + n, json.dumps(d))
        z.writestr(c + "Read_Me_First.pdf", b"%PDF-1.4")
    return b.getvalue()


def zip_tecnico():
    """Paquete «Información técnica» (Spotify Technical Log Information): no se usa; ni se abre."""
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Spotify Technical Log Information/AddedToPlaylist.json",
                   json.dumps([{"ip_addr": IP, "device": "SM-G991B", "city": "Madrid"}]))
        # aunque dentro haya algo que se llama como un historial, no se lee
        z.writestr("Spotify Technical Log Information/StreamingHistory_music_0.json",
                   json.dumps([{"endTime": "2024-01-01 10:00", "artistName": "X", "trackName": "Y", "msPlayed": 99999,
                                "ip": IP}]))
    return b.getvalue()


if __name__ == "__main__":
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "salida/my_spotify_data.zip")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(zip_ampliado())
    (destino.parent / "my_spotify_data (1).zip").write_bytes(zip_cuenta())
    (destino.parent / "my_spotify_data (2).zip").write_bytes(zip_tecnico())
    print(f"Paquetes inventados en {destino.parent}: ampliado, cuenta (1) y técnico (2)")
