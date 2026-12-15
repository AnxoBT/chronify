"""Historial de escuchas de Spotify (core/escuchas.py) con un historial inventado (tests/escuchas_ejemplo.py). Sin red."""
import gzip
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from core import config, escuchas
from core.exportify import Pista
from tests import escuchas_ejemplo as ej


class BaseEscuchas(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        p = mock.patch.object(config, "CACHE", Path(self.d.name) / "cache")
        p.start()
        self.addCleanup(p.stop)
        escuchas._MEM.update(firma=None, h=None)
        self.addCleanup(escuchas._MEM.update, firma=None, h=None)


class TestImportarEscuchas(BaseEscuchas):
    def test_zip_ampliado_y_privacidad(self):
        z = ej.zip_ampliado()
        self.assertTrue(escuchas.es_historial("cualquier_nombre.zip", z))
        r = escuchas.importar([("cualquier_nombre.zip", z)])
        esperadas = [f for f in ej.filas() if f["master_metadata_track_name"] or f["episode_name"] or f["audiobook_title"]]
        self.assertEqual(r["total"], len(esperadas))  # sin las filas vacías ni el vídeo
        crudo = gzip.decompress((config.CACHE / escuchas.ARCHIVO).read_bytes()).decode()
        for prohibido in (ej.IP, "NoGuardar", "incognito", "offline_timestamp", "SM-G991B", "iPhone15", "Chromecast",
                          "ip_addr", "user_agent"):
            self.assertNotIn(prohibido, crudo)
        h = escuchas.cargar()
        self.assertEqual(set(h.textos) - {""}, {"trackdone", "fwdbtn", "clickrow", "movil", "pc", "web", "otro", "ES", "PT", "FR"})
        # reimportar no duplica
        self.assertEqual(escuchas.importar([("otra_vez.zip", z)])["nuevas"], 0)

    def test_json_suelto_y_exportify_no(self):
        fs = ej.filas(dias=30)
        b = json.dumps(fs).encode()
        self.assertTrue(escuchas.es_historial("Streaming_History_Audio_2022_0.json", b))
        self.assertTrue(escuchas.es_historial("cualquiera.json", b))  # por el contenido
        exportify = io.BytesIO()
        with zipfile.ZipFile(exportify, "w") as zz:
            zz.writestr("Mix.csv", "Track URI,Track Name\nspotify:track:x,Y\n")
        self.assertFalse(escuchas.es_historial("spotify_playlists.zip", exportify.getvalue()))
        self.assertFalse(escuchas.es_historial("algo.json", b'{"a": 1}'))
        with self.assertRaises(ValueError):
            escuchas.importar([("algo.json", b"[]")])

    def test_reducido_y_luego_ampliado(self):
        red = json.dumps(ej.reducido()).encode()
        r = escuchas.importar([("StreamingHistory_music_0.json", red)])
        self.assertEqual(r["total"], 300)
        s = escuchas.calcular()
        self.assertTrue(s["reducido"])
        self.assertNotIn("saltos", s)
        # el ampliado de esas mismas fechas manda: lo reducido que solapa se descarta
        escuchas.importar([("my_spotify_data.zip", ej.zip_ampliado(desde=ej.datetime(2024, 11, 1, tzinfo=ej.timezone.utc), dias=120))])
        h = escuchas.cargar()
        self.assertFalse(any(f[5] & escuchas.REDUCIDO for f in h.filas))

    def test_plataforma_generica(self):
        self.assertEqual([escuchas.plataforma(x) for x in ej.PLATAFORMAS], ["movil", "pc", "movil", "web", "otro"])
        self.assertEqual(escuchas.plataforma(None), "")

    def test_detectar_en_carpeta(self):
        dd = Path(self.d.name) / "Descargas"
        (dd / "my_spotify_data" / "Spotify Extended Streaming History").mkdir(parents=True)
        (dd / "my_spotify_data" / "Spotify Extended Streaming History" / "Streaming_History_Audio_2022_0.json").write_text(
            json.dumps(ej.filas(dias=20)), encoding="utf-8")
        with mock.patch.object(config, "export_dirs", lambda: [dd]), mock.patch.dict("os.environ", {"CHRONIFY_ANDROID": "", "CHRONIFY_WEB": ""}):
            (dd / "my_spotify_data (2).zip").write_bytes(ej.zip_tecnico())
            r = escuchas.detectar()
            self.assertEqual(sum(x["nuevas"] for x in r), len(ej.filas(dias=20)) - 1)  # menos la fila vacía
            self.assertEqual(escuchas.detectar(), [])  # ya mirados: no se vuelven a leer


class TestPaquetesSpotify(BaseEscuchas):
    """Los tres paquetes de «Descargar tus datos»: cuenta, historial ampliado e información técnica."""

    def test_cuenta_solo_lo_util(self):
        z = ej.zip_cuenta()
        self.assertTrue(escuchas.es_historial("my_spotify_data.zip", z))
        abiertos = []
        original = zipfile.ZipFile.read
        with mock.patch.object(zipfile.ZipFile, "read", lambda self, n, *a: abiertos.append(n) or original(self, n, *a)):
            r = escuchas.importar([("my_spotify_data.zip", z)])
        self.assertEqual({Path(n).name for n in abiertos}, {"StreamingHistory_music_0.json", "StreamingHistory_podcast_0.json",
                                                           "YourLibrary.json", "Marquee.json", "SearchQueries.json"})
        self.assertEqual(r["paquetes"], ["cuenta"])
        self.assertEqual(r["biblioteca"], [9, 1, 2])
        self.assertEqual((r["marquee"], r["busquedas"], r["tecnico"]), (4, 3, False))
        self.assertEqual(r["total"], 301)
        crudo = gzip.decompress((config.CACHE / escuchas.ARCHIVO).read_bytes()).decode()
        for prohibido in (ej.EMAIL, ej.TARJETA, "1990-01-01", "persona_inventada", "Persona Inventada", "NoGuardar",
                          "28000", "+34600000000", "ANDROID", "searchTime", "searchInteractionURIs", "Lista inventada"):
            self.assertNotIn(prohibido, crudo)
        s = escuchas.calcular(None, set(), {})
        c = s["cuenta"]
        self.assertEqual(c["busquedas"]["top"][0]["q"] in ("queen", "the weeknd", "adele"), True)
        self.assertEqual(sum(x["n"] for x in c["busquedas"]["top"]), 40)  # "Queen " y "queen" cuentan juntas
        self.assertEqual([m["segmento"] for m in c["marquee"]][:2], ["Super Listeners", "Moderate Listeners"])
        self.assertEqual(c["biblioteca"]["artistas_sin_escuchar"]["muestra"], ["Artista seguido sin escuchar"])
        # lo guardado en la biblioteca cuenta como «lo tienes» en el cruce
        self.assertIn("Nadie - Guardada y nunca oída", [x["t"] for x in s["cruce"]["nunca"]["muestra"]])

    def test_tecnico_no_se_usa(self):
        z = ej.zip_tecnico()
        self.assertTrue(escuchas.es_historial("my_spotify_data (2).zip", z))
        with mock.patch.object(zipfile.ZipFile, "read", side_effect=AssertionError("no se abre")):
            r = escuchas.importar([("my_spotify_data (2).zip", z)])
        self.assertTrue(r["tecnico"])
        self.assertEqual((r["nuevas"], r["total"]), (0, 0))
        self.assertFalse((config.CACHE / escuchas.ARCHIVO).exists())

    def test_los_tres_juntos_y_el_ampliado_manda(self):
        escuchas.importar([("my_spotify_data.zip", ej.zip_cuenta())])
        r = escuchas.importar([("my_spotify_data (1).zip",
                                ej.zip_ampliado(desde=ej.datetime(2024, 11, 1, tzinfo=ej.timezone.utc), dias=120))])
        self.assertEqual(r["paquetes"], ["ampliado"])
        h = escuchas.cargar()
        self.assertFalse(any(f[5] & escuchas.REDUCIDO for f in h.filas))
        self.assertIn("biblioteca", h.extra)  # lo de la cuenta sigue ahí

    def test_misma_cancion_con_y_sin_id_no_sale_dos_veces(self):
        escuchas.importar([("my_spotify_data.zip", ej.zip_ampliado())])  # hasta nov-2024
        escuchas.importar([("my_spotify_data (1).zip", ej.zip_cuenta())])  # un año sin ids, en parte posterior
        s = escuchas.calcular()
        ts = [c["t"] for c in s["canciones"]]
        self.assertEqual(len(ts), len(set(ts)))
        self.assertLessEqual(s["resumen"]["canciones"], len(ej.CANCIONES))  # sin copias por venir sin id


class TestEstadisticasEscuchas(BaseEscuchas):
    def setUp(self):
        super().setUp()
        escuchas.importar([("my_spotify_data.zip", ej.zip_ampliado())])

    def test_siempre(self):
        s = escuchas.calcular()
        self.assertTrue(s["hay"])
        self.assertEqual(s["anios"], [2022, 2023, 2024])
        self.assertEqual(s["canciones"][0]["t"], "Queen - Bohemian Rhapsody")  # el peso más alto
        self.assertEqual(s["canciones"][0]["id"], "ej0BohemianRhapsody000")
        self.assertEqual(s["saltos"][0]["t"], "Los del Río - Macarena")  # la que siempre se salta
        self.assertNotIn("Macarena", [c["t"].split(" - ")[1] for c in s["canciones"][:5]])  # saltadas < 30 s: no cuentan
        r = s["resumen"]
        self.assertGreater(r["horas_podcast"], 0)
        self.assertGreater(r["horas_audiolibro"], 0)
        self.assertGreater(r["horas"], 100)
        self.assertTrue(0 < r["pct_saltadas"] < 30)
        self.assertEqual(sum(d["n"] for d in s["descubrimientos"]["por_anio"]), len(ej.CANCIONES) - 1)  # la siempre saltada no cuenta
        self.assertGreater(s["racha"]["dias"], 3)
        self.assertEqual(len(s["calor"]), 7)
        self.assertEqual(len(s["calor"][0]), 24)
        self.assertEqual({p["nombre"] for p in s["plataformas"]}, {"movil", "pc", "web", "otro"})
        self.assertEqual(s["paises"][0]["codigo"], "ES")
        self.assertNotIn("Podcast de prueba", [a["nombre"] for a in s["artistas"]])  # podcasts fuera de lo musical
        self.assertEqual(len(s["meses"]), 33)
        self.assertTrue(s["repetidas_dia"])

    def test_un_anio(self):
        s = escuchas.calcular(2023)
        self.assertEqual(s["anio"], 2023)
        self.assertEqual(len(s["por_mes"]), 12)
        self.assertNotIn("por_anio", s)
        todo = escuchas.calcular()
        self.assertLess(s["resumen"]["horas"], todo["resumen"]["horas"])

    def test_cruce_con_listas(self):
        cat = {"ej0BlindingLights00000": Pista("ej0BlindingLights00000", "Blinding Lights", "The Weeknd", "", "2019"),
               "otraCopiaQueen": Pista("otraCopiaQueen", "Bohemian Rhapsody - Remastered 2011", "Queen", "", "1975"),
               "nunca0000000000000000": Pista("nunca0000000000000000", "Canción que nunca suena", "Nadie", "", "2000")}
        s = escuchas.calcular(None, set(cat), cat)
        fuera = [c["t"] for c in s["cruce"]["fuera"]]
        self.assertNotIn("The Weeknd - Blinding Lights", fuera)  # está en tus listas por id
        self.assertNotIn("Queen - Bohemian Rhapsody", fuera)  # otra copia de la misma canción (artista + título)
        self.assertIn("Michael Jackson - Billie Jean", fuera)
        self.assertEqual(s["cruce"]["nunca"]["n"], 1)
        self.assertEqual(s["cruce"]["nunca"]["muestra"][0]["id"], "nunca0000000000000000")

    def test_por_anios_para_el_resumen(self):
        a = escuchas.por_anios()
        self.assertEqual(set(a), {2022, 2023, 2024})
        y = a[2023]
        self.assertGreater(y["minutos"], 0)
        self.assertEqual(y["top_cancion"]["titulo"], y["canciones_top"][0]["titulo"])
        self.assertTrue(y["top_artista"]["nombre"])

    def test_formato_compacto_ida_y_vuelta(self):
        h = escuchas.cargar()
        h2 = escuchas.descomprimir(escuchas.comprimir(h))
        self.assertEqual(sorted(h.filas), h2.filas)
        self.assertEqual(h.huella(), h2.huella())


class TestSincroEscuchas(BaseEscuchas):
    def test_fusion_sin_duplicados_y_aligerar(self):
        escuchas.importar([("a.zip", ej.zip_ampliado(dias=200))])
        mio = escuchas.para_sincro()
        # el otro tiene otra parte (que solapa)
        h_otro = escuchas.leer([("b.zip", ej.zip_ampliado(desde=ej.datetime(2022, 6, 1, tzinfo=ej.timezone.utc), dias=300))])
        otro = {"huella": h_otro.huella(), "z": __import__("base64").b64encode(escuchas.comprimir(h_otro)).decode()}
        self.assertTrue(escuchas.recibir(otro))
        h = escuchas.cargar()
        claves = [(f[0], f[2]) for f in h.filas]
        self.assertEqual(len(claves), len(set(claves)))
        self.assertFalse(escuchas.recibir(otro))  # ya está todo
        self.assertNotEqual(mio["huella"], h.huella())
        # si el otro ya tiene lo mismo, no se manda el historial
        d = escuchas.aligerar({"escuchas": escuchas.para_sincro()}, h.huella())
        self.assertNotIn("z", d["escuchas"])
        d = escuchas.aligerar({"escuchas": escuchas.para_sincro()}, "otra")
        self.assertIn("z", d["escuchas"])

    def test_otro_dispositivo_vacio_lo_recibe_todo(self):
        escuchas.importar([("a.zip", ej.zip_ampliado(dias=40))])
        e = escuchas.para_sincro()
        n = len(escuchas.cargar().filas)
        (config.CACHE / escuchas.ARCHIVO).unlink()
        escuchas._MEM.update(firma=None)
        self.assertTrue(escuchas.recibir(e))
        self.assertEqual(len(escuchas.cargar().filas), n)


if __name__ == "__main__":
    unittest.main()
