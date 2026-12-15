"""Tests sin red ni archivos reales: python -m unittest discover -s tests"""
import json
import unittest
from pathlib import Path

from core import analisis
from core.config import norm
from core.exportify import Lista, Pista
from core.fechas import Fechas, normalizar
from core.musicbrainz import elegir, limpiar
from tools.sembrar_fechas import fiables

R = {"mix": "Mix", "idiomas": ["Español", "Inglés", "Friki"], "friki": "Friki",
     "decadas": {"Retro": [None, 1999], "2000s": [2000, 2009], "2010s": [2010, None]},
     "generos": ["POP", "ROCK"], "no_reordenar": ["Español", "Inglés", "Friki"], "excepciones": {}}


def P(tid, fecha):
    return Pista(id=tid, titulo=tid, artistas="A", album="", fecha_spotify=fecha)


def listas(**kw):
    return {norm(k): Lista(nombre=k, origen="", mtime=0, pistas=v) for k, v in kw.items()}


class TestFechas(unittest.TestCase):
    def test_normalizar_solo_anio_va_primero(self):
        self.assertLess(normalizar("1967"), normalizar("1967-01-01"))
        self.assertLess(normalizar("1967-01"), normalizar("1967-01-04"))
        self.assertEqual(normalizar(""), "9999-99-99")

    def test_fecha_verificada_gana_a_spotify(self):
        F = Fechas({"pistas": {"a": {"fecha": "1954", "fuente": "manual"}}})
        self.assertEqual(F.info("a", P("a", "2016-01-29"))[0], "1954")
        self.assertEqual(F.info("b", P("b", "2001"))[1], "spotify-sin-verificar")

    def test_orden_desempata_misma_fecha(self):
        F = Fechas({"pistas": {"x": {"fecha": "1966", "orden": 5}, "y": {"fecha": "1966", "orden": 2}}})
        self.assertEqual(sorted(["x", "y"], key=F.clave), ["y", "x"])

    def test_fiables_subsecuencia_no_decreciente(self):
        self.assertEqual(fiables(["1959", "2016", "1962", "1963", None, "1964"]), {0, 2, 3, 5})


class TestAnalisis(unittest.TestCase):
    def setUp(self):
        self.cat = {t: P(t, f) for t, f in [("a", "1970"), ("b", "2005"), ("c", "2015"), ("f", "2001"), ("n", "1980")]}
        self.F = Fechas({"pistas": {}})

    def tipos(self, L):
        return {a["tipo"]: [p["id"] for p in a["pistas"]] for a in analisis.comprobar(L, self.cat, self.F, R)}

    def test_todo_cuadra(self):
        L = listas(Mix=["a", "b", "c", "f"], Español=["a"], Inglés=["b", "c"], Friki=["f"],
                   Retro=["a"], **{"2000s": ["b"], "2010s": ["c"]}, POP=["a", "b"], ROCK=["c"])
        t = self.tipos(L)
        t.pop("fecha_sin_verificar")
        self.assertEqual(t, {})

    def test_detecta_fallos(self):
        L = listas(Mix=["a", "b", "c"], Español=["a", "n"], Inglés=["b", "c"], Friki=[],
                   Retro=["a", "b"], **{"2000s": [], "2010s": ["c"]}, POP=["a"], ROCK=[])
        t = self.tipos(L)
        self.assertEqual(t["falta_en_mix"], ["n"])
        self.assertEqual(t["sin_genero"], ["b", "c"])
        self.assertEqual(t["decada_aprox"], ["b"])  # fecha de Spotify sin verificar: solo info
        self.F.fijar("b", "2005", "manual")
        self.assertEqual(self.tipos(L)["decada_distinta"], ["b"])  # verificada: error

    def test_ordenar_respeta_fijas_y_quita_duplicados(self):
        L = listas(Mix=["c", "a", "b", "a"], Español=["b", "a"])
        o = {x["lista"]: x for x in analisis.ordenar(L, self.cat, self.F, R)}
        self.assertEqual(o["Mix"]["orden"], ["a", "b", "c"])
        self.assertTrue(o["Español"]["fija"])


class TestSpotifyPlan(unittest.TestCase):
    """Simula la semántica de PUT /playlists/{id}/items (range_start, insert_before)."""

    def aplicar(self, actual, plan):
        cur = list(actual)
        for j, b, k in plan:
            self.assertFalse(j < b <= j + k, "insert_before no puede caer dentro del bloque")
            bloque = cur[j:j + k]
            del cur[j:j + k]
            d = b - k if b > j else b
            cur[d:d] = bloque
        return cur

    def test_aleatorio(self):
        import random
        from core.spotify import plan_movimientos
        rnd = random.Random(1)
        for n in (0, 1, 2, 7, 60):
            for _ in range(50):
                obj = list(range(n)); act = obj[:]; rnd.shuffle(act)
                self.assertEqual(self.aplicar(act, plan_movimientos(act, obj)), obj)

    def test_minimo_para_nuevas_al_final(self):
        from core.spotify import plan_movimientos
        obj = list(range(100)); act = [x for x in obj if x not in (5, 50)] + [5, 50]
        self.assertEqual(len(plan_movimientos(act, obj)), 2)

    def test_bloques_ahorran_peticiones(self):
        from core.spotify import plan_movimientos
        obj = list(range(100))
        act = obj[:10] + obj[40:70] + obj[10:40] + obj[70:]  # un bloque de 30 fuera de sitio
        plan = plan_movimientos(act, obj)
        self.assertEqual(self.aplicar(act, plan), obj)
        self.assertEqual(len(plan), 1)

    def test_rechaza_duplicados(self):
        from core.spotify import plan_movimientos
        with self.assertRaises(ValueError):
            plan_movimientos([1, 1, 2], [1, 2])


class TestMusicBrainz(unittest.TestCase):
    def test_elegir_ignora_fecha_suelta(self):
        self.assertEqual(elegir(["1965", "1970-01-01", "1970-03", "1971"]), "1970-01-01")
        self.assertEqual(elegir(["1982-11-19"]), "1982-11-19")
        self.assertIsNone(elegir([None, ""]))

    def test_limpiar_titulo(self):
        self.assertEqual(limpiar("Hey Jude - Remastered 2015"), "Hey Jude")
        self.assertEqual(limpiar("Wiggle (feat. Snoop Dogg)"), "Wiggle")
        self.assertEqual(limpiar("Sweat (A La La La La Long)"), "Sweat (A La La La La Long)")



class TestActualizar(unittest.TestCase):
    def test_version(self):
        from core.actualizar import version_tupla
        self.assertEqual(version_tupla("v1.2"), (1, 2, 0))
        self.assertGreater(version_tupla("1.10.0"), version_tupla("1.9.3"))
        self.assertEqual(version_tupla("1.1.0"), version_tupla("v1.1.0"))

    def test_fusionar_fechas(self):
        from core.actualizar import _fusionar_fechas
        local = {"a": {"fecha": "2000", "fuente": "manual"}, "b": {"fecha": "1999", "fuente": "spotify"},
                 "c": {"fecha": "1980", "fuente": "musicbrainz"}}
        nueva = {"a": {"fecha": "2001", "fuente": "musicbrainz"}, "b": {"fecha": "1970", "fuente": "manual"},
                 "c": {"fecha": "1981", "fuente": "musicbrainz"}, "d": {"fecha": "2010", "fuente": "spotify"}}
        r = _fusionar_fechas(local, nueva)
        self.assertEqual(r["a"]["fecha"], "2000")  # manual local manda
        self.assertEqual(r["b"]["fecha"], "1970")  # la release trae una más fiable
        self.assertEqual(r["c"]["fecha"], "1980")  # empate: lo local
        self.assertIn("d", r)

    def test_fusionar_reglas(self):
        from core.actualizar import _fusionar_reglas
        r = _fusionar_reglas({"mix": "Mix", "excepciones": {"sin_genero": ["x"]}},
                             {"mix": "Otro", "nueva": 1, "excepciones": {"sin_genero": ["y"], "fuera_de_mix": ["z"]}})
        self.assertEqual(r["mix"], "Mix")
        self.assertEqual(r["nueva"], 1)
        self.assertEqual(r["excepciones"], {"sin_genero": ["x", "y"], "fuera_de_mix": ["z"]})
        # el texto "_info" no se trata como lista (antes quedaba partido en letras)
        r = _fusionar_reglas({"excepciones": {"_info": "Ids…", "a": ["x"]}}, {"excepciones": {"_info": "Ids…", "a": ["y"]}})
        self.assertEqual(r["excepciones"], {"_info": "Ids…", "a": ["x", "y"]})
        r = _fusionar_reglas({"excepciones": {"_info": ["I", "d"]}}, {"excepciones": {"_info": "Ids"}})
        self.assertEqual(r["excepciones"]["_info"], "Ids")  # repara el que ya estuviera partido

    def test_sincro_fechas_gana_el_mas_reciente(self):
        from core.sincro import fusionar_fechas
        pc = {"a": {"fecha": "1980", "fuente": "manual", "m": 100}, "b": {"fecha": "1990", "fuente": "spotify"}}
        movil = {"a": {"fecha": "1981", "fuente": "manual", "m": 200}, "b": {"fecha": "1991", "fuente": "manual"},
                 "c": {"fecha": "2000", "fuente": "spotify"}}
        r = fusionar_fechas(pc, movil)
        self.assertEqual((r["a"]["fecha"], r["b"]["fecha"], r["c"]["fecha"]), ("1981", "1991", "2000"))


class TestVersiones(unittest.TestCase):
    def motivos(self, titulo, album="", spotify="2000", real=""):
        p = Pista(id="x", titulo=titulo, artistas="A", album=album, fecha_spotify=spotify)
        return [c for c, _ in analisis.motivos_version(p, real)]

    def test_directo_solo_en_la_version(self):
        self.assertEqual(self.motivos("Live And Let Die"), [])
        self.assertEqual(self.motivos("Heaven - Live"), ["directo"])
        self.assertEqual(self.motivos("Played-A-Live (The Bongo Song) - Radio Edit", "Played-A-Live (The Bongo Song)"), [])
        self.assertEqual(self.motivos("Stars", "Tonight At The Opera (Live)"), ["directo"])

    def test_versiones_buenas_no_avisan(self):
        for t in ("California Dreamin' - Single Version", "Satisfaction - Mono", "Feel So Close - Radio Edit"):
            self.assertEqual(self.motivos(t), [], t)
        self.assertEqual(self.motivos("Aqualung - Steven Wilson Stereo Remix"), ["version"])

    def test_recopilatorio_y_reedicion(self):
        self.assertEqual(self.motivos("Jump", "Best of Volume 1"), ["recopilatorio"])
        self.assertEqual(self.motivos("Twist And Shout - Remastered 2009"), ["reedicion"])
        self.assertEqual(self.motivos("Sh-Boom", spotify="2016-01-29", real="1954"), ["reedicion"])


class TestSugerencias(unittest.TestCase):
    def test_genero_por_artista_y_por_spotify(self):
        cat = {"a": Pista(id="a", titulo="a", artistas="Queen", album="", fecha_spotify="1975"),
               "b": Pista(id="b", titulo="b", artistas="Queen;David Bowie", album="", fecha_spotify="1981"),
               "c": Pista(id="c", titulo="c", artistas="Otro", album="", fecha_spotify="1990", generos=["hard rock"])}
        L = listas(ROCK=["b"], POP=[])
        r = {**R, "generos_spotify": {"ROCK": ["rock"], "POP": ["pop"]}}
        self.assertEqual([g for g, _ in analisis.sugerir_generos("a", L, cat, r)], ["ROCK"])
        self.assertEqual([g for g, _ in analisis.sugerir_generos("c", L, cat, r)], ["ROCK"])


class TestCupo(unittest.TestCase):
    def test_para_al_llegar_al_limite(self):
        from unittest import mock
        from core import spotify
        llamadas = []
        with mock.patch.object(spotify, "items", return_value=[{"id": t} for t in "cba"]), \
             mock.patch.object(spotify, "mover", side_effect=lambda *a, **k: llamadas.append(a) if len(llamadas) < 1
                               else (_ for _ in ()).throw(spotify.SpotifyCupo("x"))):
            hechos, total = spotify.aplicar_orden("pl", ["a", "b", "c"])
        self.assertEqual((hechos, total), (1, 2))

    def test_cupo_cuenta_24h(self):
        import time
        from unittest import mock
        from core import spotify
        ahora = time.time()
        with mock.patch.object(spotify, "cache_json", return_value={"escrituras": [ahora - 90000, ahora - 100, ahora - 50]}), \
             mock.patch.object(spotify, "env", return_value="3"):
            c = spotify.cupo()
        self.assertEqual((c["usadas"], c["libres"]), (2, 1))
        self.assertAlmostEqual(c["libera"], ahora - 100 + 86400, delta=1)


class TestEstadisticas(unittest.TestCase):
    def test_calcula_sin_red(self):
        from unittest import mock
        from core import estadisticas
        cat = {t: Pista(id=t, titulo=t, artistas=a, album="", fecha_spotify=f, duracion=200000, popularidad=50,
                        energia=.5, valencia=.7, bpm=120, tono=0, modo=1)
               for t, a, f in [("a", "Queen", "1975"), ("b", "Queen", "1981"), ("c", "Estopa", "1999-10-04")]}
        L = listas(Mix=["a", "b", "c"], Español=["c"], Inglés=["a", "b"], Friki=[])
        L[norm("Español")].anadidas = {"c": "2022-05-30T10:00:00Z"}
        with mock.patch.object(estadisticas, "cache_json", return_value={"queen": {"pais": "GB", "tipo": "Group"}}), \
             mock.patch.object(estadisticas.A, "manuales", return_value={"Estopa": {"pais": "ES"}}):
            s = estadisticas.calcular(L, cat, Fechas({"pistas": {}}), R)
        self.assertEqual(s["resumen"]["canciones"], 3)
        self.assertEqual({k: v["n"] for k, v in s["paises"].items()}, {"GB": 2, "ES": 1})
        self.assertEqual(s["top_artistas"][0]["nombre"], "Queen")
        self.assertEqual(s["anadidas"]["meses"][0]["n"], 1)

    def test_resumen_del_anio(self):
        """Resumen del año: géneros nuevos, el día que más añadiste y el artista/canción de cada mes."""
        from unittest import mock
        from core import estadisticas
        datos = [("a", "Queen", "1975", ["rock"], 80, "2025-03-10T12:00:00Z"),
                 ("b", "Queen", "1981", ["rock"], 60, "2026-02-04T12:00:00Z"),
                 ("c", "Queen", "1986", ["rock", "glam rock"], 90, "2026-02-04T12:00:00Z"),
                 ("d", "Estopa", "1999", ["rumba"], 40, "2026-02-20T12:00:00Z"),
                 ("e", "Estopa", "2001", ["rumba"], 50, "2026-07-01T12:00:00Z")]
        cat = {t: Pista(id=t, titulo=t, artistas=a, album="", fecha_spotify=f, generos=g, popularidad=p, duracion=180000)
               for t, a, f, g, p, _ in datos}
        L = listas(Mix=list(cat), Español=["d", "e"], Inglés=["a", "b", "c"], Friki=[])
        for n, ts in (("Español", "de"), ("Inglés", "abc")):
            L[norm(n)].anadidas = {t: x[5] for x in datos for t in ts if x[0] == t}
        with mock.patch.object(estadisticas, "cache_json", return_value={}), \
             mock.patch.object(estadisticas.A, "manuales", return_value={}):
            s = estadisticas.calcular(L, cat, Fechas({"pistas": {}}), R)
        y = s["anios"][2026]
        self.assertEqual(y["n"], 4)
        self.assertEqual(sorted(y["nuevos_generos"]), ["glam rock", "rumba"])  # rock ya estaba en 2025
        self.assertEqual(y["n_nuevos_artistas"], 1)
        self.assertEqual((y["dia"]["fecha"], y["dia"]["n"], y["dia"]["semana"]), ("04/02", 2, "miércoles"))
        self.assertEqual(y["dias_activos"], 3)
        self.assertEqual([(m["mes"], m["n"], m["artista"], m["cancion"]["id"]) for m in y["cada_mes"]],
                         [(2, 3, "Queen", "c"), (7, 1, "Estopa", "e")])
        self.assertEqual(y["generos_spotify"][0], {"nombre": "rock", "n": 2})
        self.assertEqual(y["cancion_anio"]["id"], "c")  # la más conocida de las añadidas en 2026
        self.assertEqual(s["anios"][2025]["cancion_anio"]["id"], "a")
        self.assertEqual((y["n_artistas"], y["n_generos"], y["cancion_anio"]["seg"]), (2, 3, 180))
        self.assertEqual(y["edad_media"], round((40 + 45 + 27 + 25) / 4, 1))
        self.assertIsNone(y["personalidad"])  # con menos de 5 canciones no hay etiqueta
        # para las imágenes: una canción de cada artista (la más conocida), las más conocidas y los discos
        self.assertEqual([(x["nombre"], x["pista"]) for x in y["artistas"]], [("Queen", "c"), ("Estopa", "e")])
        self.assertEqual([c["id"] for c in y["canciones_top"]], ["c", "b", "e", "d"])
        self.assertEqual(y["discos"], [])  # sin nombre de disco no se agrupa

    def test_discos_del_anio(self):
        from unittest import mock
        from core import estadisticas
        cat = {t: Pista(id=t, titulo=t, artistas=a, album=al, fecha_spotify="2020", popularidad=p, duracion=1000)
               for t, a, al, p in [("a", "Queen", "News of the World", 70), ("b", "Queen", "News Of The World", 90),
                                   ("c", "Queen", "Jazz", 50), ("d", "Estopa", "Estopa", 40)]}
        L = listas(Mix=list(cat), Español=["d"], Inglés=["a", "b", "c"], Friki=[])
        for l in L.values():
            l.anadidas = {t: "2026-05-01T10:00:00Z" for t in l.pistas}
        with mock.patch.object(estadisticas, "cache_json", return_value={}), \
             mock.patch.object(estadisticas.A, "manuales", return_value={}):
            y = estadisticas.calcular(L, cat, Fechas({"pistas": {}}), R)["anios"][2026]
        self.assertEqual([(d["artista"], d["n"], d["pista"]) for d in y["discos"]],
                         [("Queen", 2, "b"), ("Queen", 1, "c"), ("Estopa", 1, "d")])
        self.assertEqual([(d["decada"], d["n"], d["pista"]) for d in y["decadas"]], [("2020s", 4, "b")])  # su portada

    def test_personalidad(self):
        from core.estadisticas import personalidad
        self.assertIsNone(personalidad(4, 4, 4, 4, 0, 0, 0, 0))
        self.assertEqual(personalidad(100, 90, 80, 20, 100, 30, 10, 10)["tipo"], "explorador")
        self.assertEqual(personalidad(100, 10, 1, 80, 100, 20, 10, 10)["tipo"], "fiel")
        self.assertEqual(personalidad(100, 60, 20, 15, 100, 90, 10, 10)["tipo"], "eclectico")
        self.assertEqual(personalidad(100, 60, 20, 15, 100, 20, 10, 80)["tipo"], "al_dia")
        self.assertEqual(personalidad(100, 60, 20, 15, 100, 20, 80, 10)["tipo"], "nostalgico")


class TestOrdenarVarias(unittest.TestCase):
    """Ordenar varias listas en Spotify (simulado): lo no hecho queda apuntado para 'Seguir'."""

    def preparar(self, mover):
        import random
        from unittest import mock
        from core import config, spotify
        from web import server as S
        cat = {f"t{i}": Pista(id=f"t{i}", titulo=f"t{i}", artistas="A", album="", fecha_spotify=str(1960 + i)) for i in range(20)}
        random.seed(3)
        self.remoto = {}
        listas_ = {}
        for n in ("POP", "Mix"):
            ids = list(cat); random.shuffle(ids); self.remoto[n] = ids
            listas_[n] = Lista(nombre=n, origen="Spotify API", mtime=0, pistas=list(ids), spotify_id=n)
        S.ESTADO.update(listas=listas_, cat=cat, fuente="Spotify (API)", cargado="x")
        self.guardado = {}
        F = Fechas({"pistas": {t: {"fecha": cat[t].fecha_spotify} for t in cat}})
        parches = [
            mock.patch.object(spotify, "items", lambda pid: [{"id": t} for t in self.remoto[pid]]),
            mock.patch.object(spotify, "mover", mover),
            mock.patch.object(spotify, "cupo", lambda: {"libres": 500, "usadas": 0, "limite": 500, "libera": None}),
            mock.patch.object(config, "cache_json", lambda n, d=None: {"conserva_added_at": True} if n == "prueba_spotify.json"
                              else self.guardado.get(n, {})),
            mock.patch.object(config, "save_cache", lambda n, d: self.guardado.__setitem__(n, d)),
            mock.patch.object(config, "borrar_cache", lambda n: self.guardado.pop(n, None)),
            mock.patch("core.analisis.Fechas", lambda: F),
            mock.patch.object(S.historial, "registrar", lambda *a, **k: None),
        ]
        for p in parches:
            p.start()
            self.addCleanup(p.stop)
        return S

    def test_error_cualquiera_deja_pendiente(self):
        n = [0]

        def mover(pid, j, b, snap=None, largo=1):
            n[0] += 1
            if n[0] > 3:
                raise RuntimeError("Spotify PUT: 502")
            l = self.remoto[pid]; blo = l[j:j + largo]; del l[j:j + largo]; d = b - largo if b > j else b; l[d:d] = blo
        S = self.preparar(mover)
        with self.assertRaises(RuntimeError):
            S._ordenar(["POP", "Mix"])(lambda m: None)
        self.assertEqual(self.guardado[S.PENDIENTE]["listas"], ["POP", "Mix"])


class TestCopias(unittest.TestCase):
    def test_duplicada_por_copia(self):
        cat = {"a": Pista(id="a", titulo="Enjoy the Silence", artistas="Depeche Mode", album="Violator", fecha_spotify="1990"),
               "b": Pista(id="b", titulo="Enjoy the Silence - 2006 Remaster", artistas="Depeche Mode", album="Singles", fecha_spotify="1998"),
               "c": Pista(id="c", titulo="ウィーアー!", artistas="Kitadani", album="", fecha_spotify="1999"),
               "d": Pista(id="d", titulo="ウィーゴー！", artistas="Kitadani", album="", fecha_spotify="2011")}
        self.assertEqual(analisis.duplicadas_por_copia(cat, cat), [["a", "b"]])  # el japonés no se junta
        alt = {"g": Pista(id="g", titulo="Get It On", artistas="T. Rex", album="", fecha_spotify="1971"),
               "b": Pista(id="b", titulo="Bang A Gong (Get It On) (Electric Version)", artistas="T. Rex", album="", fecha_spotify="1971"),
               "s": Pista(id="s", titulo="Solo Dolo (Nightmare)", artistas="Kid Cudi", album="", fecha_spotify="2009"),
               "d": Pista(id="d", titulo="Day 'N' Nite (Nightmare)", artistas="Kid Cudi", album="", fecha_spotify="2009")}
        self.assertEqual(analisis.duplicadas_por_copia(alt, alt), [["b", "g"]])  # el paréntesis compartido no basta

    def test_buscar_principal(self):
        from unittest import mock
        from core import spotify
        mia = Pista(id="x", titulo="Skinny Love", artistas="Bon Iver", album="For Emma", fecha_spotify="2008",
                    isrc="US1", duracion=238000, popularidad=0)
        res = {"tracks": {"items": [
            {"id": "x", "name": "Skinny Love", "artists": [{"name": "Bon Iver"}], "duration_ms": 238000, "popularity": 0, "album": {}},
            {"id": "y", "name": "Skinny Love", "artists": [{"name": "Bon Iver"}], "duration_ms": 238500, "popularity": 80,
             "album": {"name": "For Emma, Forever Ago", "album_type": "album", "release_date": "2008-02-19"}},
            {"id": "z", "name": "Skinny Love", "artists": [{"name": "Birdy"}], "duration_ms": 201000, "popularity": 90, "album": {}}]}}
        with mock.patch.object(spotify, "call", return_value=res):
            self.assertEqual(spotify.buscar_principal(mia)["id"], "y")  # Birdy es otra artista (cover): fuera

    def test_cambiar_en_todas_las_listas_y_heredar_fecha(self):
        from unittest import mock
        from core import config, spotify
        from web import server as S
        cat = {t: Pista(id=t, titulo=t, artistas="A", album="", fecha_spotify="2000") for t in ("x", "o1", "o2")}
        L = {"Mix": Lista(nombre="Mix", origen="", mtime=0, pistas=["o1", "x", "o2"], spotify_id="m"),
             "Inglés": Lista(nombre="Inglés", origen="", mtime=0, pistas=["x"], spotify_id="i"),
             "Liked_Songs": Lista(nombre="Liked_Songs", origen="", mtime=0, pistas=["x"], solo_lectura=True)}
        S.ESTADO.update(listas=L, cat=cat, fuente="Spotify (API)", cargado="x")
        guardado = {S.COPIAS: {"x": {"propuesta": {"id": "y", "album": "Buena", "fecha": "2000", "popularidad": 80,
                                                   "album_tipo": "album"}, "hecho": False}}}
        F = Fechas({"pistas": {"x": {"fecha": "1999-05-01", "fuente": "manual"}}})
        llamadas = []
        with mock.patch.object(spotify, "anadir", lambda pid, t, pos=None: llamadas.append(("+", pid, t, pos))), \
             mock.patch.object(spotify, "quitar", lambda pid, t: llamadas.append(("-", pid, t))), \
             mock.patch.object(spotify, "cupo", lambda: {"libres": 500, "usadas": 0, "limite": 500, "libera": None}), \
             mock.patch.object(config, "cache_json", lambda n, d=None: guardado.get(n, {})), \
             mock.patch.object(config, "save_cache", lambda n, d: guardado.__setitem__(n, d)), \
             mock.patch.object(config, "guardar_fechas"), mock.patch.object(config, "rules", lambda: {"excepciones": {}}), \
             mock.patch.object(S, "Fechas", lambda: F), mock.patch.object(S.historial, "registrar", lambda *a, **k: None):
            S._cambiar_copias(["x"])(lambda m: None)
        self.assertEqual(L["Mix"].pistas, ["o1", "y", "o2"])  # en el mismo sitio
        self.assertEqual(L["Inglés"].pistas, ["y"])
        self.assertEqual(L["Liked_Songs"].pistas, ["x"])  # solo lectura: no se toca
        self.assertIn(("+", "m", "y", 1), llamadas)
        self.assertEqual(F.pistas["y"]["fecha"], "1999-05-01")  # hereda la fecha verificada
        self.assertTrue(guardado[S.COPIAS]["x"]["hecho"])

    def test_para_si_no_cabe_en_el_cupo(self):
        from unittest import mock
        from core import config, spotify
        from web import server as S
        L = {"Mix": Lista(nombre="Mix", origen="", mtime=0, pistas=["x"], spotify_id="m"),
             "Inglés": Lista(nombre="Inglés", origen="", mtime=0, pistas=["x"], spotify_id="i")}
        S.ESTADO.update(listas=L, cat={}, fuente="Spotify (API)", cargado="x")
        guardado = {S.COPIAS: {"x": {"propuesta": {"id": "y", "album": "B", "fecha": "", "popularidad": 1, "album_tipo": ""}, "hecho": False}}}
        with mock.patch.object(spotify, "anadir", side_effect=AssertionError), mock.patch.object(spotify, "quitar", side_effect=AssertionError), \
             mock.patch.object(spotify, "cupo", lambda: {"libres": 3, "usadas": 497, "limite": 500, "libera": 0}), \
             mock.patch.object(config, "cache_json", lambda n, d=None: guardado.get(n, {})), \
             mock.patch.object(S, "Fechas", lambda: Fechas({"pistas": {}})), mock.patch.object(config, "rules", lambda: {}):
            r = S._cambiar_copias(["x"])(lambda m: None)  # necesita 4 cambios y quedan 3: ni empieza
        self.assertEqual(r["cambiadas"], 0)
        self.assertEqual(L["Mix"].pistas, ["x"])


class TestLecturaIncremental(unittest.TestCase):
    def test_solo_relee_lo_cambiado(self):
        from unittest import mock
        from core import spotify
        guardado = {spotify.LECTURA_CACHE: {
            "_version": spotify.LECTURA_VERSION,
            "A": {"firma": "s1", "items": [{"id": "a"}]},
            "B": {"firma": "viejo", "items": [{"id": "b"}]},
            "_liked": {"firma": "3:z", "items": [{"id": "z"}, {"id": "y"}, {"id": "x"}]}}}
        leidas = []
        liked = [{"id": "n"}, {"id": "z"}, {"id": "y"}, {"id": "x"}]  # una nueva por arriba

        def call(metodo, url, params=None, body=None):
            leidas.append(url)
            lim = (params or {}).get("limit", 50)
            return {"total": len(liked), "items": [{"track": {"id": x["id"]}} for x in liked[:lim]], "next": None}
        with mock.patch.object(spotify, "call", call),              mock.patch.object(spotify, "items", lambda pid: leidas.append(pid) or [{"id": "b2"}]),              mock.patch.object(spotify, "cache_json", lambda n, d=None: guardado.get(n, {})),              mock.patch.object(spotify, "save_cache", lambda n, d: guardado.__setitem__(n, d)):
            out, n = spotify._lectura_incremental([("A", "A", "s1"), ("B", "B", "s2"), ("Liked", None, None)])
        self.assertEqual([x["id"] for x in out["A"]], ["a"])
        self.assertEqual([x["id"] for x in out["B"]], ["b2"])
        self.assertEqual([x["id"] for x in out["Liked"]], ["n", "z", "y", "x"])
        self.assertEqual(n, 2)
        self.assertNotIn("A", leidas)
        self.assertEqual(guardado[spotify.LECTURA_CACHE]["B"]["firma"], "s2")


class TestVersionBuena(unittest.TestCase):
    def test_original_musicbrainz(self):
        from unittest import mock
        from core import musicbrainz
        mia = Pista(id="x", titulo="Still Loving You - Live", artistas="Scorpions", album="Comeblack", fecha_spotify="2011")
        rg = lambda t, tipo, sec=(): {"title": t, "primary-type": tipo, "secondary-types": list(sec)}
        res = {"recordings": [
            {"score": 100, "title": "Still Loving You", "artist-credit": [{"name": "Scorpions"}], "disambiguation": "live", "releases": [
                {"status": "Official", "date": "1979", "release-group": rg("Tokyo Tapes", "Album")}]},
            {"score": 100, "title": "Still Loving You", "artist-credit": [{"name": "Scorpions"}], "releases": [
                {"status": "Official", "date": "1990", "release-group": rg("Best of Rockers", "Album", ["Compilation"])},
                {"status": "Official", "date": "1984-03-27", "release-group": rg("Love at First Sting", "Album")},
                {"status": "Official", "date": "1984-01", "release-group": rg("Still Loving You", "Single")}]},
            {"score": 100, "title": "Still Loving You", "artist-credit": [{"name": "Otra"}], "releases": [
                {"status": "Official", "date": "1970", "release-group": rg("Cover", "Album")}]}]}
        guardado = {}
        with mock.patch.object(musicbrainz, "_get", return_value=res),              mock.patch.object(musicbrainz, "cache_json", lambda n, d=None: guardado.get(n, {})),              mock.patch.object(musicbrainz, "save_cache", lambda n, d: guardado.__setitem__(n, d)):
            o = musicbrainz.original(mia)
        self.assertEqual(o, {"disco": "Love at First Sting", "tipo": "Album", "fecha": "1984-03-27", "single": "1984-01"})
        self.assertEqual(musicbrainz.original(mia, cache=guardado[musicbrainz.CACHE]), o)
        self.assertIsNone(musicbrainz.original(Pista(id="y", titulo="Otra", artistas="X", album="", fecha_spotify=""), cache={}))

    def test_buscar_original_spotify(self):
        from unittest import mock
        from core import spotify
        mia = Pista(id="x", titulo="Still Loving You - Live", artistas="Scorpions", album="Comeblack", fecha_spotify="2011")
        t = lambda i, nombre, alb, tipo, fecha, **k: {"id": i, "name": nombre, "artists": [{"name": "Scorpions"}],
                                                     "album": {"name": alb, "album_type": tipo, "release_date": fecha}, **k}
        res = {"tracks": {"items": [
            t("x", "Still Loving You - Live", "Comeblack", "album", "2011"),
            t("r", "Still Loving You - Remastered 2015", "Love at First Sting (Remastered)", "album", "2015"),
            t("c", "Still Loving You", "Best of Rockers 'n' Ballads", "compilation", "1990"),
            t("g", "Still Loving You", "Love at First Sting", "album", "1984-03-27", is_playable=False),
            t("o", "Still Loving You", "Love at First Sting", "album", "1984-03-27")]}}
        mb = {"disco": "Love at First Sting", "tipo": "Album", "fecha": "1984-03-27"}
        with mock.patch.object(spotify, "call", return_value=res):
            self.assertEqual(spotify.buscar_original(mia, mb, "1984-03-27")["id"], "o")
        # si la original es el directo (la fecha real es la del directo), una de estudio posterior no vale
        tarde = {"tracks": {"items": [t("e", "Still Loving You", "Otro disco", "album", "2013")]}}
        with mock.patch.object(spotify, "call", return_value=tarde):
            self.assertIsNone(spotify.buscar_original(mia, None, "1993"))
        # una remasterizada no se cambia por otra remasterizada
        rem = Pista(id="r", titulo="Still Loving You - Remastered 2015", artistas="Scorpions", album="X", fecha_spotify="2015")
        solo = {"tracks": {"items": [t("r2", "Still Loving You - 2011 Remaster", "Y", "album", "2011")]}}
        with mock.patch.object(spotify, "call", return_value=solo):
            self.assertIsNone(spotify.buscar_original(rem, None, "1984"))

    def test_no_disponible(self):
        from core import spotify
        x = spotify._item({"track": {"id": "nuevo", "uri": "spotify:track:nuevo", "is_playable": True,
                                     "linked_from": {"id": "viejo", "uri": "spotify:track:viejo"}}})
        self.assertEqual((x["id"], x["uri"], x["disponible"]), ("viejo", "spotify:track:viejo", True))
        self.assertFalse(spotify._item({"track": {"id": "g", "is_playable": False}})["disponible"])
        cat = {"g": Pista(id="g", titulo="T", artistas="A", album="", fecha_spotify="2000", disponible=False)}
        listas = {"L": Lista(nombre="L", origen="", mtime=0, pistas=["g"])}
        tipos = [a["tipo"] for a in analisis.comprobar(listas, cat, Fechas(), {"excepciones": {}})]
        self.assertIn("no_disponible", tipos)
        tipos = [a["tipo"] for a in analisis.comprobar(listas, cat, Fechas(), {"excepciones": {"no_disponible": ["g"]}})]
        self.assertNotIn("no_disponible", tipos)


class TestCopia(unittest.TestCase):
    def test_crear_y_restaurar(self):
        import tempfile
        import zipfile
        from pathlib import Path
        from unittest import mock
        from core import config, copia
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            datos, clave = d / "datos", d / "home" / ".android" / "chronify-release.jks"
            (datos / "cache" / "actualizacion").mkdir(parents=True)
            (datos / ".env").write_text("SPOTIFY_CLIENT_ID=x")
            (datos / "cache" / "musicbrainz.json").write_text("{}")
            (datos / "cache" / "actualizacion" / "basura").write_text("x")
            clave.parent.mkdir(parents=True)
            clave.write_bytes(b"clave")
            with mock.patch.object(config, "DATOS", datos), mock.patch.object(config, "ROOT", d / "raiz"),                  mock.patch.object(copia, "CLAVE", clave), mock.patch.object(copia, "carpeta", lambda: d / "copias"):
                for _ in range(7):
                    r = copia.crear()
                    nombres = zipfile.ZipFile(r["ruta"]).namelist()
                (datos / ".env").write_text("cambiado")
                clave.unlink()
                copia.restaurar(r["ruta"])
                self.assertEqual((datos / ".env").read_text(), "SPOTIFY_CLIENT_ID=x")
                self.assertEqual(clave.read_bytes(), b"clave")
            self.assertIn("cache/musicbrainz.json", nombres)
            self.assertIn("android-clave/chronify-release.jks", nombres)
            self.assertNotIn("cache/actualizacion/basura", nombres)
            self.assertLessEqual(len(list((d / "copias").glob("chronify-copia-*.zip"))), copia.GUARDAR)


class TestParaCualquiera(unittest.TestCase):
    """La app sirve sin configurar nada (otra persona con sus propias listas)."""

    def test_reglas_por_defecto(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest import mock
        from core import config
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "rules.json"
            with mock.patch.object(config, "RULES", ruta), mock.patch.object(config, "DATOS", Path(d)):
                r = config.rules()
                self.assertTrue(ruta.exists())
                self.assertEqual(r["mix"], "")
                self.assertIn("Liked_Songs", r["solo_lectura"])
                ruta.write_text(json.dumps({"mix": "Todo", "excepciones": {"sin_genero": ["x"]}}), encoding="utf-8")
                r = config.rules()  # lo tuyo manda y se completa con las claves que falten
                self.assertEqual(r["mix"], "Todo")
                self.assertEqual(r["excepciones"]["sin_genero"], ["x"])
                self.assertIn("misma_cancion", r["excepciones"])
                self.assertIn("generos_spotify", r)

    def test_comprobar_sin_configurar(self):
        cat = {t: Pista(id=t, titulo=t, artistas="A", album="", fecha_spotify="2001") for t in "abc"}
        listas = {"Cosas": Lista(nombre="Cosas", origen="", mtime=0, pistas=["a", "b", "a"]),
                  "Otra": Lista(nombre="Otra", origen="", mtime=0, pistas=["c"])}
        R = {"mix": "", "idiomas": [], "decadas": {}, "generos": [], "excepciones": {}}
        avisos = analisis.comprobar(listas, cat, Fechas({"pistas": {}}), R)
        tipos = {a["tipo"] for a in avisos}
        self.assertNotIn("faltan_listas", tipos)
        self.assertIn("duplicadas", tipos)
        nuevas = next(a for a in avisos if a["tipo"] == "fecha_sin_verificar")
        self.assertEqual({p["id"] for p in nuevas["pistas"]}, {"a", "b", "c"})  # sin Mix: todas tus listas

    def test_conocimiento_se_anade_sin_pisar(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest import mock
        from core import config, conocimiento
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "con").mkdir()
            (d / "con" / "artistas_mb.json").write_text(json.dumps({"queen": {"pais": "GB"}, "abba": {"pais": "SE"}}))
            (d / "cache").mkdir()
            (d / "cache" / "artistas_mb.json").write_text(json.dumps({"queen": {"pais": "XX"}}))
            with mock.patch.object(conocimiento, "CARPETA", d / "con"), mock.patch.object(config, "CACHE", d / "cache"):
                self.assertEqual(conocimiento.sembrar(), 1)
                self.assertEqual(conocimiento.sembrar(), 0)  # sin cambios en conocimiento/ no vuelve a trabajar
                c = config.cache_json("artistas_mb.json")
        self.assertEqual(c, {"queen": {"pais": "XX"}, "abba": {"pais": "SE"}})

    def test_guardar_tus_listas(self):
        from unittest import mock
        from core import config
        from web import server as S
        guardado = {}
        actual = {"mix": "Mix", "idiomas": ["B", "A"], "generos": [], "decadas": {}, "no_reordenar": [], "ignorar": [],
                  "excepciones": {"sin_genero": ["x"]}}
        with mock.patch.object(config, "rules", lambda: dict(actual)), \
             mock.patch.object(config, "guardar_reglas", lambda r: guardado.update(r)), \
             mock.patch.object(S.historial, "registrar", lambda *a, **k: None):
            S.guardar_listas({"mix": "Mix", "idiomas": ["A", "B", "C"], "friki": "Z", "generos": ["POP"],
                              "decadas": {"Viejo": [None, "1999"]}, "no_reordenar": ["A"], "ignorar": []})
            self.assertEqual(guardado["idiomas"], ["B", "A", "C"])  # conserva el orden que tenían
            self.assertEqual(guardado["decadas"], {"Viejo": [None, 1999]})
            self.assertEqual(guardado["friki"], "")  # no forma parte del Mix: se descarta
            self.assertEqual(guardado["excepciones"], {"sin_genero": ["x"]})
            with self.assertRaises(ValueError):
                S.guardar_listas({"decadas": {"Mal": [2000, 1990]}})
            with self.assertRaises(ValueError):
                S.guardar_listas({"mix": "A", "idiomas": ["A"]})


class TestCuentasSpotify(unittest.TestCase):
    """Cuentas distintas: Premium, gratis y no autorizada en la app (simuladas: sin red)."""

    def _llamar(self, codigo, cuerpo):
        import io
        from unittest import mock
        from urllib.error import HTTPError
        from core import spotify
        guardado = {}

        def abrir(req, *a, **k):
            if codigo == 200:
                return mock.MagicMock(__enter__=lambda s: io.BytesIO(cuerpo.encode()), __exit__=lambda *a: None)
            raise HTTPError(req.full_url, codigo, "x", {}, io.BytesIO(cuerpo.encode()))
        with mock.patch.object(spotify, "_abrir", abrir), mock.patch.object(spotify, "_token", lambda: "t"), \
             mock.patch.object(spotify, "bloqueado_hasta", lambda: None), \
             mock.patch.object(spotify, "save_cache", lambda n, d: guardado.__setitem__(n, d)):
            try:
                return spotify.comprobar_cuenta(), guardado
            except Exception as e:  # noqa: BLE001
                return e, guardado

    def test_premium(self):
        info, _ = self._llamar(200, '{"id": "u", "product": "premium"}')
        self.assertEqual((info["premium"], info["error"]), (True, None))

    def test_gratis(self):
        from core import spotify
        info, _ = self._llamar(200, '{"id": "u", "product": "free"}')
        self.assertEqual(info["error"], spotify.SIN_PREMIUM)

    def test_dueno_sin_premium(self):
        from core import spotify
        info, g = self._llamar(403, '{"error": {"status": 403, "message": "Active premium subscription required for the owner of the app."}}')
        self.assertEqual(info["error"], spotify.SIN_PREMIUM)

    def test_no_autorizada(self):
        from core import spotify
        info, g = self._llamar(403, '{"error": {"status": 403, "message": "Check settings on developer.spotify.com/dashboard, the user may not be registered."}}')
        self.assertEqual(info["error"], spotify.NO_AUTORIZADA)
        self.assertEqual(g[spotify.CUENTA_CACHE]["error"], spotify.NO_AUTORIZADA)


class TestOtraPersona(unittest.TestCase):
    """De principio a fin con un zip de Exportify inventado (tests/ejemplo.py): otra cuenta, sin configurar nada."""

    def test_zip_de_otra_persona(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        from core import exportify
        import copy
        from tests.ejemplo import FECHAS_EJEMPLO, zip_ejemplo
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "spotify_playlists.zip").write_bytes(zip_ejemplo())
            with mock.patch.object(exportify, "export_dirs", lambda: [Path(d)]):
                listas, cat = exportify.cargar(["Saved_Albums"], "", ["Liked_Songs"])
        self.assertEqual(sorted(listas), ["Liked_Songs", "Mis favoritas", "Rock"])  # la de otra cuenta, fuera
        R = {"mix": "", "idiomas": [], "decadas": {}, "generos": [], "excepciones": {}, "solo_lectura": ["Liked_Songs"]}
        avisos = {a["tipo"]: a for a in analisis.comprobar(listas, cat, Fechas(copy.deepcopy(FECHAS_EJEMPLO)), R)}
        self.assertIn("duplicadas", avisos)
        self.assertEqual([p["id"] for p in avisos["fecha_sin_verificar"]["pistas"]], ["0000000000000000000000"])
        orden = {o["lista"]: o for o in analisis.ordenar(listas, cat, Fechas(copy.deepcopy(FECHAS_EJEMPLO)), R)}
        self.assertTrue(orden["Liked_Songs"]["fija"])
        self.assertFalse(orden["Mis favoritas"]["fija"])
        F = Fechas(copy.deepcopy(FECHAS_EJEMPLO))
        fechas = [F.clave(t, cat[t]) for t in orden["Rock"]["orden"]]
        self.assertEqual(fechas, sorted(fechas))  # por fecha real


LOCAL = {"Host": "127.0.0.1:8766"}
POST = {**LOCAL, "X-Chronify": "1", "Content-Type": "application/json"}


class TestPuenteWeb(unittest.TestCase):
    """web/navegador.py atiende las peticiones como el servidor (lo que hace en el navegador, sin Pyodide)."""

    def test_despachar(self):
        from web import navegador
        codigo, cab, cuerpo = navegador.despachar("GET", "/api/ping", LOCAL, b"")
        self.assertEqual((codigo, json.loads(cuerpo)["app"]), (200, "chronify"))
        self.assertEqual(navegador.despachar("GET", "/no-existe", LOCAL, b"")[0], 404)
        codigo, _, cuerpo = navegador.despachar("POST", "/api/reglas", POST, b'{"decadas": {"X": [2000, 1990]}}')
        self.assertEqual(codigo, 400)  # validación igual que en el PC

    def test_pagina_y_estaticos(self):
        from web import navegador
        for ruta, tipo in (("/", "text/html"), ("/js/app.js", "text/javascript"), ("/estilos.css", "text/css"),
                           ("/mundo.json", "application/json")):
            codigo, cab, _ = navegador.despachar("GET", ruta, LOCAL, b"")
            self.assertEqual((codigo, cab["Content-Type"].split(";")[0]), (200, tipo), ruta)
        self.assertEqual(navegador.despachar("GET", "/js/../server.py", LOCAL, b"")[0], 404)

    def test_tareas_sin_hilos(self):
        from web import navegador
        hecho = []

        def falla():
            raise RuntimeError("x")
        navegador._HiloWeb(target=falla).start()
        navegador._HiloWeb(target=hecho.append, args=(1,)).start()
        self.assertTrue(navegador.hay_tareas())
        self.assertEqual(navegador.ejecutar_tareas(), 2)  # la que falla no para a las demás
        self.assertEqual(hecho, [1])
        self.assertFalse(navegador.hay_tareas())


class TestSeguridad(unittest.TestCase):
    """Otras webs (o apps del móvil) no pueden usar el servidor local."""

    def test_peticiones_de_fuera(self):
        from web import navegador
        d = navegador.despachar
        self.assertEqual(d("GET", "/api/estado", {"Host": "evil.example:8766"}, b"")[0], 403)  # DNS rebinding
        self.assertEqual(d("POST", "/api/reglas", {**LOCAL, "Content-Type": "text/plain"}, b"{}")[0], 403)  # sin cabecera
        self.assertEqual(d("POST", "/api/reglas", {**POST, "Origin": "https://evil.example"}, b"{}")[0], 403)

    def test_clave_android(self):
        from unittest import mock
        from web import navegador, server
        with mock.patch.object(server, "SECRETO", "s3creto"):
            d = navegador.despachar
            self.assertEqual(d("GET", "/api/historial", LOCAL, b"")[0], 403)  # otra app del móvil
            self.assertEqual(d("GET", "/api/ping", LOCAL, b"")[0], 200)
            codigo, cab, _ = d("GET", "/?k=s3creto", LOCAL, b"")
            self.assertEqual(codigo, 302)
            self.assertIn("HttpOnly", cab["Set-Cookie"])
            self.assertEqual(d("GET", "/api/historial", {**LOCAL, "Cookie": "chronify=s3creto"}, b"")[0], 200)
            self.assertEqual(d("GET", "/api/historial", {**LOCAL, "X-Chronify-Clave": "s3creto"}, b"")[0], 200)
            self.assertEqual(d("GET", "/api/historial", {**LOCAL, "Cookie": "chronify=otra"}, b"")[0], 403)

    def test_restaurar_no_sale_de_su_sitio(self):
        import io
        import tempfile
        import zipfile
        from pathlib import Path
        from unittest import mock
        from core import config, copia
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            datos = d / "datos"
            datos.mkdir()
            for malo in ("../fuera.txt", "cache/../../fuera.txt", "/abs.txt", "C:/abs.txt", "core/config.py"):
                b = io.BytesIO()
                with zipfile.ZipFile(b, "w") as z:
                    z.writestr("LEEME.txt", "x")
                    z.writestr(malo, "malo")
                with mock.patch.object(config, "DATOS", datos), mock.patch.object(copia, "carpeta", lambda: d / "c"):
                    try:
                        copia.restaurar(io.BytesIO(b.getvalue()))
                    except ValueError:
                        pass
            self.assertFalse((d / "fuera.txt").exists())
            self.assertFalse((datos / "core").exists())  # código: nunca se restaura
            with self.assertRaises(ValueError):  # un zip cualquiera no es una copia
                b = io.BytesIO()
                with zipfile.ZipFile(b, "w") as z:
                    z.writestr("otra.txt", "x")
                copia.restaurar(io.BytesIO(b.getvalue()))


class TestLikedConLocales(unittest.TestCase):
    def test_pista_local_no_obliga_a_releer(self):
        from unittest import mock
        from core import spotify
        previas = [{"id": "b"}, {"id": "a"}]
        pagina = [{"track": {"id": "c"}}, {"track": {"id": "b"}}]  # c nueva; antes había 1 local sin id
        llamadas = []

        def call(m, url, params=None, body=None):
            llamadas.append(url)
            return {"items": pagina, "next": None}
        with mock.patch.object(spotify, "call", call), mock.patch.object(spotify, "guardadas", side_effect=AssertionError):
            out = spotify._liked_nuevas(previas, total=4, sin_id=1)
        self.assertEqual([x["id"] for x in out], ["c", "b", "a"])
        self.assertEqual(len(llamadas), 1)


class TestPKCE(unittest.TestCase):
    def test_login_sobrevive_a_recargar(self):
        from unittest import mock
        from urllib.parse import parse_qs, urlparse
        from core import spotify
        guardado = {}
        with mock.patch.object(spotify, "cache_json", lambda n, d=None: guardado.get(n, {})), \
             mock.patch.object(spotify, "save_cache", lambda n, d: guardado.__setitem__(n, d)), \
             mock.patch.object(spotify, "env", lambda k, d="": "cid"), \
             mock.patch.object(spotify, "_token_request", lambda datos: datos), \
             mock.patch.object(spotify, "comprobar_cuenta", lambda: None):
            state = parse_qs(urlparse(spotify.url_login()).query)["state"][0]
            datos = spotify.callback("codigo", state)  # otra "página" (se lee de disco, no de memoria)
            self.assertTrue(datos["code_verifier"])
            with self.assertRaises(ValueError):  # un state solo vale una vez
                spotify.callback("codigo", state)


class TestSincroPendiente(unittest.TestCase):
    def test_gana_lo_mas_reciente(self):
        from core import sincro
        viejo = {"listas": ["Mix"], "m": 100}
        hecho = {"listas": [], "m": 200}  # ya se terminó en el otro dispositivo
        self.assertEqual(sincro._elegir_estado("spotify_pendiente.json", viejo, hecho), hecho)
        self.assertEqual(sincro._elegir_estado("spotify_pendiente.json", hecho, viejo), hecho)
        self.assertEqual(sincro._elegir_estado("spotify_pendiente.json", {"listas": ["Mix"]}, hecho), hecho)  # sin "m"


class TestLikedEnListaNueva(unittest.TestCase):
    def test_solo_si_se_pide(self):
        cat = {t: Pista(id=t, titulo=t, artistas="A", album="", fecha_spotify=f) for t, f in (("a", "2001"), ("b", "1990"))}
        listas = {"Liked_Songs": Lista(nombre="Liked_Songs", origen="", mtime=0, pistas=["a", "b"], solo_lectura=True)}
        F = Fechas({"pistas": {}})
        o = analisis.ordenar(listas, cat, F, {"excepciones": {}})[0]
        self.assertTrue(o["fija"])  # por defecto no se toca
        o = analisis.ordenar(listas, cat, F, {"excepciones": {}, "liked_ordenar": True})[0]
        self.assertFalse(o["fija"])
        self.assertTrue(o["en_lista_nueva"])
        self.assertEqual(o["orden"], ["b", "a"])

    def test_crear_o_rellenar(self):
        from unittest import mock
        from core import spotify
        llamadas = []

        def call(metodo, ruta, cuerpo=None, params=None):
            llamadas.append((metodo, ruta, len((cuerpo or {}).get("uris", []))))
            return {"id": "nueva"}
        ids = [f"t{i}" for i in range(250)]
        with mock.patch.object(spotify, "call", call), mock.patch.object(spotify, "mis_listas", lambda: [{"id": "vieja", "name": "X"}]):
            self.assertEqual(spotify.crear_o_rellenar("X", ids, None), "nueva")
            self.assertEqual(llamadas, [("POST", "/me/playlists", 0), ("POST", "/playlists/nueva/items", 100),
                                        ("POST", "/playlists/nueva/items", 100), ("POST", "/playlists/nueva/items", 50)])
            llamadas.clear()
            self.assertEqual(spotify.crear_o_rellenar("X", ids, "vieja"), "vieja")  # existe: se reemplaza su contenido
            self.assertEqual(llamadas[0], ("PUT", "/playlists/vieja/items", 100))
            llamadas.clear()
            spotify.crear_o_rellenar("X", ids[:5], "borrada")  # ya no está entre tus listas: se crea otra
            self.assertEqual(llamadas[0][:2], ("POST", "/me/playlists"))


class TestIdioma(unittest.TestCase):
    """Interfaz en inglés: todo texto fijo de index.html tiene traducción y el catálogo está bien formado."""

    def _catalogo(self):
        import re
        from pathlib import Path
        texto = (Path(__file__).resolve().parent.parent / "web/js/idioma-en.js").read_text(encoding="utf-8")
        exactos = {}
        for linea in texto.splitlines():
            if linea.startswith('  "'):
                k, v = json.loads("{" + linea.strip().rstrip(",") + "}").popitem()
                exactos[k] = v
            elif linea.startswith("  ["):
                re.compile(json.loads(linea.strip().rstrip(","))[0])  # cada patrón es una expresión válida
        return exactos

    def test_index_traducido(self):
        from html.parser import HTMLParser
        from pathlib import Path
        exactos = {" ".join(k.split()): v for k, v in self._catalogo().items()}
        faltan = []

        class P(HTMLParser):
            pila = []

            def handle_starttag(self, tag, attrs):
                a = dict(attrs)
                if tag not in ("br", "img", "input", "meta", "link"):
                    self.pila.append((tag, "data-sin-traducir" in a))
                for at in ("title", "placeholder"):
                    if a.get(at) and not any(x for _, x in self.pila):
                        self.ver(a[at])

            def handle_endtag(self, tag):
                while self.pila and self.pila.pop()[0] != tag:
                    pass

            def handle_data(self, data):
                if any(t in ("script", "style", "code") or x for t, x in self.pila):
                    return
                self.ver(data)

            def ver(self, t):
                t = " ".join(t.split())
                iguales = {"Chronify", "Spotify", "Exportify", "Rock", "Pop", "general", "Client ID", "Redirect URI",
                           "developer.spotify.com/dashboard"}  # se dicen igual en inglés
                if sum(c.isalpha() for c in t) >= 3 and t not in iguales and t not in exactos:
                    faltan.append(t)
        P().feed((Path(__file__).resolve().parent.parent / "web/index.html").read_text(encoding="utf-8"))
        self.assertEqual(faltan, [], "textos de index.html sin traducir en web/js/idioma-en.js")


class TestNovedades(unittest.TestCase):
    def test_cambios_desde_tu_version(self):
        # CHANGELOG de prueba (el real cambia con cada versión)
        import tempfile
        from pathlib import Path
        from unittest import mock

        from core import actualizar
        tmp = Path(tempfile.mkdtemp())
        (tmp / "CHANGELOG.md").write_text(
            "# Cambios\n\n## v1.1.0 — 2026-12-01\n\n- **Novedades**: una ventana\n  resume los cambios.\n\n"
            "## v1.0.0 — 2026-11-13\n\nPrimera versión pública.\n\n- Ordenar por fecha real\n  cualquier lista.\n",
            encoding="utf-8")
        (tmp / "CHANGELOG.en.md").write_text(
            "# Changelog\n\n## v1.1.0 — 2026-12-01\n\n- **What's new**: a window sums up the changes.\n",
            encoding="utf-8")
        parche = mock.patch.object(actualizar.config, "ROOT", tmp)
        parche.start()
        self.addCleanup(parche.stop)
        n = actualizar.novedades("0.0.1", "es", hasta="1.1.0")
        self.assertEqual([x["version"] for x in n][:2], ["1.1.0", "1.0.0"])  # de la más nueva a la más antigua
        self.assertTrue(all(x["puntos"] for x in n))
        self.assertEqual(actualizar.novedades("1.1.0", "es", hasta="1.1.0"), [])  # ya la tenías
        self.assertEqual([x["version"] for x in actualizar.novedades("1.0.0", "es", hasta="1.1.0")], ["1.1.0"])
        en = actualizar.novedades("1.0.0", "en", hasta="1.1.0")[0]["puntos"][0]
        self.assertIn("What's new", en)  # en inglés, del CHANGELOG.en.md
        self.assertNotIn("  ", actualizar.novedades("0.0.1", "es", hasta="1.0.0")[0]["puntos"][0])  # líneas unidas


class TestWifi(unittest.TestCase):
    def test_cifrado(self):
        from core import cifrado
        codigo = cifrado.codigo_nuevo()
        self.assertEqual(len(cifrado.normalizar(codigo)), 10)
        ks = cifrado.claves(codigo.lower(), b"s" * 16)  # da igual mayúsculas y guion
        datos = bytes(range(256)) * 300
        p = cifrado.sellar(ks, b"c", datos)
        self.assertNotIn(datos[:64], p)  # no viaja en claro
        self.assertEqual(cifrado.abrir(ks, b"c", p), datos)
        with self.assertRaises(ValueError):  # al revés (respuesta usada como petición)
            cifrado.abrir(ks, b"s", p)
        alterado = bytearray(p); alterado[-1] ^= 1
        with self.assertRaises(ValueError):
            cifrado.abrir(ks, b"c", bytes(alterado))
        with self.assertRaises(ValueError):  # otro código
            cifrado.abrir(cifrado.claves("AAAAA-AAAAA", b"s" * 16), b"c", p)

    def test_sincronizar_de_verdad(self):
        """Dos Chronify en este PC (uno espera y otro conecta) por una conexión de red real."""
        from unittest import mock
        from core import sincro, wifi
        recibido = []
        mios = {"lado": "conecta"}
        with mock.patch.object(sincro, "datos", lambda: dict(mios)),              mock.patch.object(sincro, "recibir", lambda d: recibido.append(d) or ["fechas"]),              mock.patch.object(sincro, "zip_reciente", lambda: (None, 0)),              mock.patch.object(wifi, "ip_local", lambda: "127.0.0.1"):
            e = wifi.esperar()
            try:
                self.assertTrue(e["esperando"])
                with self.assertRaises(RuntimeError):  # código equivocado
                    wifi.conectar(e["direccion"], "ZZZZZ-ZZZZZ", log=lambda m: None)
                self.assertEqual(wifi.ESTADO["fallos"], 1)
                res = wifi.conectar(e["direccion"], e["codigo"], log=lambda m: None)
            finally:
                wifi.parar()
        self.assertEqual(res["aqui"], ["fechas"])
        self.assertEqual(res["alli"], ["fechas"])
        self.assertEqual(len(recibido), 2)  # cada lado recibió los datos del otro
        self.assertFalse(wifi.ESTADO["esperando"])  # tras sincronizar se cierra sola

    def test_se_cierra_con_intentos_fallidos(self):
        from unittest import mock
        from core import wifi
        with mock.patch.object(wifi, "ip_local", lambda: "127.0.0.1"):
            e = wifi.esperar()
            try:
                for _ in range(wifi.MAX_FALLOS):
                    with self.assertRaises(RuntimeError):
                        wifi.conectar(e["direccion"], "ZZZZZ-ZZZZZ", log=lambda m: None)
                import time
                time.sleep(0.5)
                self.assertFalse(wifi.ESTADO["esperando"])
                self.assertIn("intentos", wifi.ESTADO["error"])
            finally:
                wifi.parar()


class TestListasCreadas(unittest.TestCase):
    def test_no_se_cuentan_dos_veces(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        from core import config, exportify
        from tests.ejemplo import zip_ejemplo
        from web import server as S
        with mock.patch.object(config, "cache_json", lambda n, d=None: {"Liked_Songs": {"id": "x", "nombre": "Mis favoritas"}}
                               if n == S.CREADAS else {}), mock.patch.object(config, "rules", lambda: {"ignorar": ["Saved_Albums"]}):
            ign = S.ignoradas()
        self.assertEqual(ign, ["Saved_Albums", "Mis favoritas"])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "spotify_playlists.zip").write_bytes(zip_ejemplo())
            with mock.patch.object(exportify, "export_dirs", lambda: [Path(d)]):
                listas, _ = exportify.cargar(["mis_FAVORITAS"], "", [])  # mismo nombre escrito distinto
        self.assertNotIn("Mis favoritas", listas)

    def test_ignoradas_con_nombres_de_antes_y_por_id(self):
        from unittest import mock
        from core import config, spotify
        from web import server as S
        creadas = {"Liked_Songs": {"id": "c1", "nombre": "Liked Songs · by date", "antes": ["Canciones que te gustan · por fecha"]}}
        with mock.patch.object(config, "cache_json", lambda n, d=None: creadas if n == S.CREADAS else {}), \
                mock.patch.object(config, "rules", lambda: {"ignorar": ["Saved_Albums"]}):
            self.assertEqual(S.ignoradas(), ["Saved_Albums", "Liked Songs · by date", "Canciones que te gustan · por fecha"])
            self.assertEqual(S.ignoradas_ids(), {"c1"})
        # por la API, la creada no se lee aunque la hayas renombrado en Spotify (Estadísticas no la cuenta)
        mias = [{"id": "p1", "name": "Mix", "owner": {"id": "yo"}, "snapshot_id": "s"},
                {"id": "c1", "name": "Mi copia", "owner": {"id": "yo"}, "snapshot_id": "s"}]
        leidas = []

        def lectura(fuentes, progreso=None):
            leidas.extend(n for n, _, _ in fuentes)
            return {n: [] for n, _, _ in fuentes}, len(fuentes)
        with mock.patch.object(spotify, "yo", lambda: {"id": "yo"}), mock.patch.object(spotify, "mis_listas", lambda: mias), \
                mock.patch.object(spotify, "_lectura_incremental", lectura):
            listas, _ = spotify.cargar(["Saved_Albums"], ["Liked_Songs"], ignorar_ids={"c1"})
        self.assertEqual(sorted(listas), ["Liked_Songs", "Mix"])
        self.assertNotIn("Mi copia", leidas)

    def test_crear_ordenada_en_otro_idioma_renombra(self):
        from unittest import mock
        from core import config, spotify
        from web import server as S
        llamadas, guardado = [], {}
        mias = [{"id": "c1", "name": "Canciones que te gustan · por fecha"}]

        def call(m, ruta, cuerpo=None, params=None):
            llamadas.append((m, ruta, cuerpo))
            return {"id": "nueva"}
        with mock.patch.object(spotify, "call", call), mock.patch.object(spotify, "mis_listas", lambda: mias):
            pid = spotify.crear_o_rellenar("Liked Songs · by date", ["a", "b"], "c1", "Sorted")
            self.assertEqual(pid, "c1")
            self.assertIn(("PUT", "/playlists/c1", {"name": "Liked Songs · by date", "description": "Sorted"}), llamadas)
            llamadas.clear()
            spotify.crear_o_rellenar("Canciones que te gustan · por fecha", ["a"], "c1")  # mismo nombre: no se renombra
            self.assertEqual([r for _, r, _ in llamadas], ["/playlists/c1/items"])
        # el servidor la guarda con el nombre nuevo y recuerda el viejo (zip de Exportify anterior)
        o = {"clave": "Liked_Songs", "lista": "Liked_Songs", "en_lista_nueva": True, "orden": ["a", "b"]}
        previas = {"Liked_Songs": {"id": "c1", "nombre": "Canciones que te gustan · por fecha"}}
        with mock.patch.object(S.analisis, "ordenar", lambda *a: [o]), \
                mock.patch.object(spotify, "cupo", lambda: {"libres": 100}), \
                mock.patch.object(spotify, "crear_o_rellenar", lambda nombre, ids, pid=None, d="": pid), \
                mock.patch.object(config, "cache_json", lambda n, d=None: previas if n == S.CREADAS else {}), \
                mock.patch.object(config, "save_cache", lambda n, v: guardado.update({n: v})), \
                mock.patch.object(S.historial, "registrar", lambda *a, **k: None):
            r = S._crear_ordenada("Liked_Songs", "en")(lambda m: None)
        self.assertEqual(r["nombre"], "Liked Songs · by date")
        self.assertEqual(guardado[S.CREADAS]["Liked_Songs"], {"id": "c1", "nombre": "Liked Songs · by date",
                                                              "antes": ["Canciones que te gustan · por fecha"]})


class TestEndpointAlternativo(unittest.TestCase):
    """POST /me/playlists → /users/{id}/playlists solo si el primero no se puede usar; los demás errores, tal cual."""

    def _crear(self, error):
        from unittest import mock
        from core import spotify
        llamadas = []

        def call(m, ruta, cuerpo=None, params=None):
            llamadas.append(ruta)
            if ruta == "/me/playlists" and m == "POST":
                raise error
            return {"id": "n"}
        with mock.patch.object(spotify, "call", call), mock.patch.object(spotify, "mis_listas", lambda: []), \
                mock.patch.object(spotify, "yo", lambda: {"id": "yo"}):
            try:
                spotify.crear_o_rellenar("X", ["a"])
            finally:
                self.usado = "/users/yo/playlists" in llamadas

    def test_endpoint_que_no_vale(self):
        from core import spotify
        for codigo in (403, 404, 405, 410):
            with self.subTest(codigo=codigo):
                self._crear(spotify.SpotifyHTTP(codigo, f"Spotify POST /me/playlists: {codigo} x"))
                self.assertTrue(self.usado)

    def test_errores_reales_no_pasan_al_otro(self):
        from core import spotify
        errores = [spotify.SpotifyHTTP(c, f"Spotify POST /me/playlists: {c} x") for c in (400, 401, 500, 502, 503)]
        errores += [spotify.SpotifyBloqueado("bloqueado"), spotify.SpotifyCupo("cupo"),
                    spotify.SpotifyNoDisponible(spotify.SIN_PREMIUM), RuntimeError("Spotify POST /me/playlists: 404 x")]
        for e in errores:
            with self.subTest(error=str(e)):
                with self.assertRaises(type(e)):
                    self._crear(e)
                self.assertFalse(self.usado)

    def test_call_da_el_codigo(self):
        import io
        from unittest import mock
        from urllib.error import HTTPError
        from core import spotify

        def falla(codigo, texto):
            def abrir(req, *a, **k):
                raise HTTPError(req.full_url, codigo, "x", {}, io.BytesIO(texto.encode()))
            return abrir
        with mock.patch.object(spotify, "bloqueado_hasta", lambda: None), \
                mock.patch.object(spotify, "cupo", lambda: {"libres": 100}), \
                mock.patch.object(spotify, "_apuntar_escritura", lambda: None), \
                mock.patch.object(spotify, "_token", lambda: "t"), mock.patch.dict(spotify.PAUSA, {"GET": 0, "escritura": 0}):
            for codigo, texto, tipo in ((403, "Forbidden", spotify.SpotifyHTTP), (404, "Not found", spotify.SpotifyHTTP),
                                        (401, "The access token expired", spotify.SpotifyHTTP),
                                        (403, "Active premium subscription required", spotify.SpotifyNoDisponible)):
                with self.subTest(codigo=codigo, texto=texto), mock.patch.object(spotify, "_abrir", falla(codigo, texto)), \
                        mock.patch.object(spotify, "save_cache", lambda *a: None):
                    with self.assertRaises(tipo) as cm:
                        spotify.call("POST", "/me/playlists", {})
                    self.assertEqual(spotify._endpoint_no_vale(cm.exception), codigo in (403, 404) and tipo is spotify.SpotifyHTTP)
                    self.assertIn(str(codigo) if tipo is spotify.SpotifyHTTP else "Premium", str(cm.exception))


class TestHistorial(unittest.TestCase):
    def test_uids_unicos_y_no_deshace_si_cambio_despues(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        from core import historial
        from web import server as S
        with tempfile.TemporaryDirectory() as d, mock.patch.object(historial, "ARCHIVO", Path(d) / "h.jsonl"):
            uids = {historial.registrar("fecha", "x")["uid"] for _ in range(200)}
            self.assertEqual(len(uids), 200)
            a = historial.registrar("fecha", "A", id="t", antes={"fecha": "1984"}, despues={"fecha": "1985"})
            historial.registrar("fecha", "B", id="t", antes={"fecha": "1985"}, despues={"fecha": "1986"})
            datos = {"pistas": {"t": {"fecha": "1986"}}}
            with mock.patch.object(S, "Fechas", lambda: Fechas(datos)), mock.patch.object(S.config, "guardar_fechas") as g:
                with self.assertRaises(ValueError):  # A ya no es el estado actual: no se pisa B
                    S.deshacer(a["uid"])
                g.assert_not_called()


if __name__ == "__main__":
    unittest.main()


class TestDiscos(unittest.TestCase):
    """Estadísticas de discos: agrupar por disco + artista, totales de MusicBrainz (simulado, sin red)."""

    def _cat(self):
        def p(t, titulo, artistas, album, fecha="1977-02-04", ms=200000):
            return t, Pista(id=t, titulo=titulo, artistas=artistas, album=album, fecha_spotify=fecha, duracion=ms)
        return dict([
            p("r1", "Dreams", "Fleetwood Mac", "Rumours"), p("r2", "Go Your Own Way", "Fleetwood Mac", "Rumours"),
            p("r3", "The Chain", "fleetwood mac", "RUMOURS"),  # misma clave (mayúsculas)
            p("t1", "Tusk", "Fleetwood Mac", "Tusk", "1979"),  # se llama como la canción: parece single
            p("x1", "Bohemian Rhapsody", "Queen", "A Night at the Opera", "1975"),
            p("x2", "Love of My Life", "Queen", "A Night at the Opera", "1975"),
            p("b1", "Uno", "Artista A", "Banda Sonora", "2001-05-01"), p("b2", "Dos", "Artista B", "Banda Sonora", "2001-05-01"),
            p("b3", "Tres", "Artista C;Artista A", "Banda Sonora", "2001-05-01"),
            p("s1", "Sin disco", "Nadie", ""),
        ])

    def test_agrupar(self):
        from core import discos
        g = discos.agrupar(self._cat())
        por = {(v["artista"], discos._k(v["disco"])): sorted(v["ids"]) for v in g.values()}
        self.assertEqual(por[("Fleetwood Mac", "rumours")], ["r1", "r2", "r3"])
        self.assertEqual(por[(discos.VARIOS, "bandasonora")], ["b1", "b2", "b3"])
        self.assertNotIn("s1", [t for v in g.values() for t in v["ids"]])
        self.assertEqual(discos.limpiar("Rumours (Super Deluxe)"), "Rumours")
        self.assertEqual(discos.limpiar("Abbey Road - Remastered 2009"), "Abbey Road")
        self.assertEqual(discos.limpiar("Sweat (A La La La La Long)"), "Sweat (A La La La La Long)")

    def test_calcular_con_totales(self):
        from core import discos
        cache = {discos.clave_cache("Fleetwood Mac", "Rumours"): {"tipo": "Album", "pistas": 3, "ms": 2340000, "fecha": "1977-02-04"},
                 discos.clave_cache("Queen", "A Night at the Opera"): {"tipo": "Album", "pistas": 12, "ms": 2580000, "fecha": "1975-11-21"},
                 discos.clave_cache("Fleetwood Mac", "Tusk"): ""}  # buscado y no encontrado
        s = discos.calcular(self._cat(), cache, hoy=2026)
        r = s["resumen"]
        self.assertEqual((r["discos"], r["singles"], r["completos"], r["con_total"]), (3, 1, 0, 2))  # Rumours (3) < 5 canciones
        self.assertEqual([d["disco"] for d in s["mas_canciones"]], ["Rumours", "Banda Sonora", "A Night at the Opera"])  # empate: más completo antes
        self.assertEqual([d["disco"] for d in s["largos"]], ["A Night at the Opera", "Rumours"])  # sin singles ni varios
        self.assertEqual(s["mas_pistas"][0]["total"], 12)
        self.assertEqual([d["pct"] for d in s["mas_completos"]], [17])  # 2 de 12; Rumours no llega a 5 canciones
        self.assertEqual(s["por_decada"], [{"decada": "1970s", "n": 2}, {"decada": "2000s", "n": 1}])
        self.assertEqual(s["artistas"], [])  # Tusk es single: Fleetwood Mac solo tiene un disco
        self.assertEqual(len(s["curiosidades"]), 5)
        self.assertEqual(s["curiosidades"][1]["v"], "17 %")  # de media: solo los discos con porcentaje
        # sin nada buscado no se rompe y no hay porcentajes
        s = discos.calcular(self._cat(), {}, hoy=2026)
        self.assertEqual((s["resumen"]["con_total"], s["mas_completos"], s["largos"]), (0, [], []))

    def test_completo(self):
        from core import discos
        cat = {f"q{i}": Pista(id=f"q{i}", titulo=f"T{i}", artistas="Queen", album="Disco", fecha_spotify="1980") for i in range(6)}
        s = discos.calcular(cat, {discos.clave_cache("Queen", "Disco"): {"tipo": "Album", "pistas": 6, "ms": 1}}, hoy=2026)
        self.assertEqual((s["resumen"]["completos"], s["completos"][0]["pct"]), (1, 100))

    def test_pendientes(self):
        from core import discos
        cat = self._cat()
        cache = {discos.clave_cache("Queen", "A Night at the Opera"): ""}
        # primero los que más canciones tienes; los que parecen single, al final; varios artistas nunca
        self.assertEqual(discos.pendientes(cat, cache), [("Fleetwood Mac", "Rumours"), ("Fleetwood Mac", "Tusk")])

    def test_buscar_musicbrainz(self):
        from unittest import mock
        from core import discos, musicbrainz
        rg = {"id": "rg1", "title": "Rumours", "primary-type": "Album"}
        cred = [{"name": "Fleetwood Mac"}]
        rel = lambda i, n, fecha, titulo="Rumours", score=100, **k: {"id": i, "score": score, "title": titulo, "status": "Official",
                                                                    "date": fecha, "track-count": n, "artist-credit": cred,
                                                                    "release-group": k.get("grupo", rg)}
        busqueda = {"releases": [rel("a", 11, "1977-02-04"), rel("b", 11, "1977"), rel("c", 38, "2013", "Rumours (Super Deluxe)"),
                                 rel("d", 11, "1975", grupo={"id": "otro", "primary-type": "Single"}),
                                 rel("e", 10, "1970", "Rumours", score=50)]}
        disco = {"media": [{"tracks": [{"length": 200000}] * 11}]}
        llamadas, guardado = [], {}

        def get(url):
            llamadas.append(url)
            return disco if "/release/" in url else busqueda
        with mock.patch.object(musicbrainz, "_get", get), \
             mock.patch.object(discos, "cache_json", lambda n, d=None: guardado.get(n, {})), \
             mock.patch.object(discos, "save_cache", lambda n, d: guardado.__setitem__(n, d)):
            r = discos.buscar("Fleetwood Mac", "Rumours")
            self.assertEqual((r["pistas"], r["ms"], r["tipo"], r["fecha"]), (11, 2200000, "Album", "1977"))
            self.assertRegex(llamadas[-1], r"/release/[ab]\?")  # una edición normal (11), no la deluxe ni el single
            n = len(llamadas)
            self.assertEqual(discos.buscar("Fleetwood Mac", "Rumours"), r)  # de la caché, sin peticiones
            self.assertEqual(len(llamadas), n)
            discos.buscar("Fleetwood Mac", "Rumours (Super Deluxe)")  # edición especial: la de ese nombre
            self.assertIn("/release/c?", llamadas[-1])
            self.assertEqual(discos.buscar("Fleetwood Mac", "Otro disco"), "")  # no encontrado: también se guarda
            self.assertIn(discos.clave_cache("Fleetwood Mac", "Otro disco"), guardado[musicbrainz.CACHE])

    def test_en_estadisticas(self):
        from unittest import mock
        from core import estadisticas
        cat = self._cat()
        L = listas(Mix=list(cat))
        with mock.patch.object(estadisticas, "cache_json", return_value={}), \
             mock.patch.object(estadisticas.A, "manuales", return_value={}):
            s = estadisticas.calcular(L, cat, Fechas({"pistas": {}}), {"mix": "Mix"})
        self.assertEqual(s["discos"]["resumen"]["discos"], 3)


class TestCrearLista(unittest.TestCase):
    """Crear lista: familias de géneros, deducción por listas de género, filtros combinados y sin duplicados."""

    def setUp(self):
        P = lambda i, art, tit, g, isrc="", pop=50: Pista(i, tit, art, "", "", generos=g, isrc=isrc, popularidad=pop)
        self.cat = {p.id: p for p in [
            P("a", "Banda", "Uno", ["hard rock"]), P("b", "Banda", "Dos", ["rock clásico", "glam metal"]),
            P("c", "Otra", "Tres", ["pop"]), P("d", "Banda", "Uno (Remastered)", ["hard rock"], pop=10),  # copia de "a"
            P("e", "Sin", "Cuatro", []), P("f", "X", "Cinco", ["rock"]), P("g", "Y", "Seis", ["rock"]),
            P("h", "Z", "Siete", ["rock"]), P("i", "W", "Ocho", ["rock"]), P("j", "Q", "Nueve", ["reggaetón"])]}
        self.F = Fechas({"pistas": {"a": {"fecha": "1985"}, "b": {"fecha": "1979"}, "c": {"fecha": "1986"},
                                    "d": {"fecha": "1985"}, "e": {"fecha": "1984"}, "f": {"fecha": "2001"},
                                    "g": {"fecha": "1981"}, "h": {"fecha": "1990"}, "i": {"fecha": "1970"},
                                    "j": {"fecha": "2010"}}})
        self.listas = {"Todo": Lista("Todo", "csv", 0, list("abcdefghij") + ["a"]),
                       "Duras": Lista("Duras", "csv", 0, list("abefghi")),
                       "Ajena": Lista("Ajena", "csv", 0, ["c"], ajena=True)}
        self.R = {"generos": ["Duras"]}

    def test_familias(self):
        from core.crear import familias_de
        self.assertEqual(familias_de("rock clásico"), ["rock"])
        self.assertEqual(sorted(familias_de("glam metal")), ["metal"])
        self.assertEqual(familias_de("reggaetón"), ["latino"])  # no es reggae
        self.assertEqual(familias_de("happy hardcore"), ["electronica"])
        self.assertEqual(familias_de("algo raro"), ["otros"])

    def test_sin_genero_hereda_de_su_lista(self):
        from core import crear
        self.assertEqual(crear.deducidas(self.listas, self.cat, self.R), {"Duras": ["rock"]})
        ids = crear.filtrar(self.listas, self.cat, self.R, {"fuentes": ["Todo"], "familias": ["rock"]}, self.F)
        self.assertIn("e", ids)  # sin género, pero está en una lista de género de rock

    def test_rock_de_los_80_sin_duplicados_y_por_fecha(self):
        from core import crear
        ids = crear.filtrar(self.listas, self.cat, self.R,
                            {"fuentes": ["Todo"], "familias": ["rock"], "desde": 1980, "hasta": 1989}, self.F)
        self.assertEqual(ids, ["g", "e", "a"])  # "d" es otra copia de "a" (menos escuchada); "a" repetida una vez

    def test_subgenero_y_lista_suman(self):
        from core import crear
        ids = crear.filtrar(self.listas, self.cat, self.R, {"fuentes": ["Todo"], "subgeneros": ["pop", "reggaetón"]}, self.F)
        self.assertEqual(ids, ["c", "j"])

    def test_listas_ajenas_fuera(self):
        from core import crear
        self.assertEqual(crear.filtrar(self.listas, self.cat, self.R, {"fuentes": ["Ajena"]}, self.F), [])
        op = crear.opciones(self.listas, self.cat, self.R)
        self.assertNotIn("Ajena", [f["nombre"] for f in op["fuentes"]])

    def test_nombre_sugerido(self):
        from core.crear import nombre_sugerido
        self.assertEqual(nombre_sugerido({"familias": ["rock"], "desde": 1980, "hasta": 1989}, {}, {}, {}), "Rock · años 80")
        self.assertEqual(nombre_sugerido({"familias": ["rock"], "desde": 1980, "hasta": 1989}, {}, {}, {}, "en"), "Rock · 80s")

    def test_lista_mezclada_no_deduce(self):
        """Una lista de ambiente (mitad rock, mitad pop) no reparte su familia a las canciones sin género."""
        from core import crear
        for i in range(4):
            self.cat[f"p{i}"] = Pista(f"p{i}", f"T{i}", f"A{i}", "", "", generos=["pop"])
        self.listas["Chill"] = Lista("Chill", "csv", 0, ["e", "f", "g", "h", "i", "p0", "p1", "p2", "p3"])
        self.assertNotIn("Chill", crear.deducidas(self.listas, self.cat, {"generos": ["Chill"]}))

    def test_guardadas_se_fusionan_al_sincronizar(self):
        """Listas guardadas entre PC y móvil: por nombre gana lo más reciente; olvidar también viaja; formato 1.4.0."""
        from core.crear import fusionar_guardadas
        pc = {"Rock 80": {"filtro": {"desde": 1980}, "m": 10}, "Vieja": {"filtro": {}, "m": 5}}
        movil = {"Rock 80": {"filtro": {"desde": 1981}, "m": 20}, "Vieja": {"borrada": True, "m": 8},
                 "Nueva": {"filtro": {"familias": ["pop"]}, "m": 30}, "De la 1.4.0": {"desde": 1990}}
        r = fusionar_guardadas(pc, movil)
        self.assertEqual(r["Rock 80"]["filtro"], {"desde": 1981})
        self.assertTrue(r["Vieja"]["borrada"])
        self.assertIn("Nueva", r)
        self.assertEqual(r["De la 1.4.0"], {"filtro": {"desde": 1990}, "m": 0})
        self.assertEqual(fusionar_guardadas(r, pc), r)  # lo más antiguo no pisa


class ZipDelMovil(unittest.TestCase):
    def _sincro(self, zip_pc, zip_movil):
        from unittest import mock
        from core import sincro, config
        guardados, subidos = [], []

        def movil(ruta, cuerpo=None, cab=None, timeout=60):
            if ruta == "/api/importar":
                subidos.append(cab["X-Nombre"])
            return {"zip": zip_movil} if cuerpo is None else {"cambios": []}

        with mock.patch.object(sincro, "movil_conectado", lambda: (True, "")), \
                mock.patch.object(sincro, "_adb", lambda *a, **k: ""), \
                mock.patch.object(sincro, "_abrir_app", lambda log, forzar=False: None), \
                mock.patch.object(sincro, "_instalar_si_nueva", lambda log: None), \
                mock.patch.object(sincro, "_movil", movil), \
                mock.patch.object(sincro, "datos", lambda: {}), \
                mock.patch.object(sincro, "recibir", lambda d: []), \
                mock.patch.object(sincro, "zip_reciente", lambda: (Path("spotify_playlists.zip"), zip_pc)), \
                mock.patch.object(sincro, "_zip_del_movil", lambda: ("spotify_playlists (3).zip", b"PK")), \
                mock.patch.object(sincro, "guardar_zip", lambda n, z, m: guardados.append((n, m))), \
                mock.patch.object(config, "save_cache", lambda *a: None):
            with mock.patch.object(Path, "read_bytes", lambda self: b"PK"):
                r = sincro.sincronizar_movil(log=lambda m: None)
        return r, guardados, subidos

    def test_trae_el_del_movil_si_es_mas_nuevo(self):
        r, guardados, subidos = self._sincro(1000, 5000)
        self.assertEqual(guardados, [("spotify_playlists (3).zip", 5000)])
        self.assertEqual(subidos, [])
        self.assertIn("zip de Exportify", r["pc"])

    def test_pasa_el_del_pc_si_es_mas_nuevo(self):
        r, guardados, subidos = self._sincro(5000, 1000)
        self.assertEqual(guardados, [])
        self.assertEqual(subidos, ["spotify_playlists.zip"])

    def test_iguales_no_mueve_nada(self):
        _, guardados, subidos = self._sincro(5000, 5000)
        self.assertEqual((guardados, subidos), ([], []))


class TestLikedUnaListaMas(unittest.TestCase):
    """v1.6.0: Canciones que te gustan es una lista más (salvo que no se reordena en su sitio) y cualquier lista se
    puede ordenar en una copia. Las reglas de antes (liked_ordenar) siguen funcionando igual."""

    def setUp(self):
        self.cat = {t: Pista(id=t, titulo=t, artistas=t.upper(), album="", fecha_spotify=f)
                    for t, f in (("a", "2001"), ("b", "1990"), ("c", "1975"), ("d", "2015"))}
        self.F = Fechas({"pistas": {}})

    def liked(self, pistas):
        return Lista(nombre="Liked_Songs", origen="", mtime=0, pistas=pistas, solo_lectura=True)

    def test_migracion_liked_ordenar(self):
        import tempfile
        from unittest import mock
        from core import config
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "rules.json"
            with mock.patch.object(config, "RULES", ruta), mock.patch.object(config, "DATOS", Path(d)):
                ruta.write_text(json.dumps({"mix": "Mix", "liked_ordenar": True, "solo_lectura": ["Liked_Songs"]}), encoding="utf-8")
                antes = ruta.read_text(encoding="utf-8")
                r = config.rules()
                self.assertEqual(r["copia_ordenada"], ["Liked_Songs"])
                self.assertEqual(r["solo_lectura"], ["Liked_Songs"])
                self.assertEqual(ruta.read_text(encoding="utf-8"), antes)  # leer no reescribe tu archivo
                ruta.write_text(json.dumps({"liked_ordenar": False}), encoding="utf-8")
                self.assertEqual(config.rules()["copia_ordenada"], [])
                ruta.write_text(json.dumps({"liked_ordenar": True, "copia_ordenada": ["Rock"]}), encoding="utf-8")
                self.assertEqual(config.rules()["copia_ordenada"], ["Rock"])  # lo nuevo manda

    def test_ordenar_en_copia_cualquier_lista(self):
        listas = {"Liked_Songs": self.liked(["a", "b"]), "Rock": Lista(nombre="Rock", origen="", mtime=0, pistas=["a", "c"])}
        o = {x["lista"]: x for x in analisis.ordenar(listas, self.cat, self.F, {"excepciones": {}, "solo_lectura": ["Liked_Songs"]})}
        self.assertTrue(o["Liked_Songs"]["fija"])  # por defecto, solo lectura: como antes
        self.assertFalse(o["Rock"]["fija"])
        self.assertFalse(o["Rock"]["en_lista_nueva"])
        o = {x["lista"]: x for x in analisis.ordenar(listas, self.cat, self.F, {"excepciones": {}, "copia_ordenada": ["Rock", "Liked_Songs"]})}
        for n in ("Rock", "Liked_Songs"):
            self.assertTrue(o[n]["en_lista_nueva"])
            self.assertFalse(o[n]["fija"])
        self.assertEqual(o["Rock"]["orden"], ["c", "a"])

    def test_guardar_compatible(self):
        from unittest import mock
        from core import config
        from web import server as S
        guardado = {}
        actual = {"mix": "", "idiomas": [], "generos": [], "decadas": {}, "no_reordenar": ["Rock"], "ignorar": [],
                  "solo_lectura": ["Liked_Songs"], "liked_ordenar": False, "excepciones": {}}
        with mock.patch.object(config, "rules", lambda: dict(actual)), \
             mock.patch.object(config, "guardar_reglas", lambda r: guardado.update(r)), \
             mock.patch.object(S.historial, "registrar", lambda *a, **k: None):
            S.guardar_listas({"copia_ordenada": ["Liked_Songs", "Rock"], "no_reordenar": ["Rock", "Pop"]})
            self.assertEqual(guardado["copia_ordenada"], ["Liked_Songs", "Rock"])
            self.assertEqual(guardado["no_reordenar"], ["Pop"])  # en una copia o en su sitio, no las dos
            self.assertTrue(guardado["liked_ordenar"])  # lo entienden las versiones anteriores al sincronizar
            self.assertEqual(guardado["solo_lectura"], ["Liked_Songs"])  # sin mandarlo, se queda igual
            S.guardar_listas({"liked_ordenar": True})  # una página de antes
            self.assertEqual(guardado["copia_ordenada"], ["Liked_Songs"])

    def test_liked_como_general_y_como_genero(self):
        R = {"mix": "Liked_Songs", "idiomas": ["Rock", "Pop"], "decadas": {}, "generos": [], "excepciones": {}}
        listas = {"Liked_Songs": self.liked(["a", "b", "c"]), "Rock": Lista(nombre="Rock", origen="", mtime=0, pistas=["a", "d"]),
                  "Pop": Lista(nombre="Pop", origen="", mtime=0, pistas=["b"])}
        av = {a["tipo"]: a for a in analisis.comprobar(listas, self.cat, self.F, R)}
        self.assertEqual([p["id"] for p in av["falta_en_mix"]["pistas"]], ["d"])
        self.assertEqual([p["id"] for p in av["sin_idioma"]["pistas"]], ["c"])
        R = {"mix": "Todo", "idiomas": [], "decadas": {}, "generos": ["Liked_Songs"], "excepciones": {}}
        listas = {"Liked_Songs": self.liked(["a"]), "Todo": Lista(nombre="Todo", origen="", mtime=0, pistas=["a", "b"])}
        av = {a["tipo"]: a for a in analisis.comprobar(listas, self.cat, self.F, R)}
        self.assertEqual([p["id"] for p in av["sin_genero"]["pistas"]], ["b"])

    def test_sin_configurar_cuenta_igual(self):
        from core import crear, estadisticas
        R = {"mix": "", "idiomas": [], "decadas": {}, "generos": [], "excepciones": {}}
        # solo con Canciones que te gustan
        listas = {"Liked_Songs": self.liked(["a", "b"])}
        nuevas = next(a for a in analisis.comprobar(listas, self.cat, self.F, R) if a["tipo"] == "fecha_sin_verificar")
        self.assertEqual({p["id"] for p in nuevas["pistas"]}, {"a", "b"})
        self.assertEqual(estadisticas.elegir_lista(listas, R)[0], "Liked_Songs")
        # Crear: por defecto todas tus listas, sin trato especial a Liked
        listas["Otra"] = Lista(nombre="Otra", origen="", mtime=0, pistas=["c"])
        op = crear.opciones(listas, self.cat, R)
        self.assertTrue(all(f["marcada"] for f in op["fuentes"]))
        self.assertEqual(op["total"], 3)
        self.assertEqual(set(crear.filtrar(listas, self.cat, R, {}, self.F)), {"a", "b", "c"})
        # ninguna lista
        self.assertEqual(analisis.comprobar({}, self.cat, self.F, R), [])
        self.assertEqual(analisis.ordenar({}, self.cat, self.F, R), [])

    def test_no_se_anade_a_solo_lectura(self):
        from unittest import mock
        from core import config
        from web import server as S
        listas = {"Liked_Songs": self.liked(["a"])}
        with mock.patch.dict(S.ESTADO, {"listas": listas, "cat": self.cat}), \
             mock.patch.object(config, "rules", lambda: {"generos": ["Liked_Songs"], "decadas": {}}):
            with self.assertRaisesRegex(ValueError, "solo lectura"):
                S._cambiar_lista("b", None, "Liked_Songs")(lambda m: None)


class TestDescubrir(unittest.TestCase):
    """Sincronizar por Wi-Fi sin escribir la dirección: el que conecta pregunta en la red y el que recibe contesta.
    Todo por 127.0.0.1 (sin red de verdad)."""

    def _puerto_libre(self):
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        p = s.getsockname()[1]
        s.close()
        return p

    def test_encuentra_y_sincroniza_solo_con_el_codigo(self):
        from unittest import mock
        from core import sincro, wifi
        puerto = self._puerto_libre()
        with mock.patch.object(wifi, "PUERTO_DESCUBRIR", puerto), \
             mock.patch.object(wifi, "_destinos", lambda p=None: [("127.0.0.1", puerto)]), \
             mock.patch.object(wifi, "ip_local", lambda: "127.0.0.1"), \
             mock.patch.object(sincro, "datos", lambda: {}), mock.patch.object(sincro, "recibir", lambda d: ["fechas"]), \
             mock.patch.object(sincro, "zip_reciente", lambda: (None, 0)):
            e = wifi.esperar()
            try:
                import time
                time.sleep(0.2)  # que esté escuchando
                hallados = wifi.descubrir(1.5)
                self.assertEqual([h["direccion"] for h in hallados], [e["direccion"]])
                self.assertEqual(hallados[0]["nombre"], "PC")
                self.assertNotIn(wifi.cifrado.normalizar(e["codigo"]).encode(), wifi._anuncio(1))  # sin el código
                res = wifi.conectar("", e["codigo"].lower().replace("-", ""), log=lambda m: None)
            finally:
                wifi.parar()
        self.assertEqual(res["aqui"], ["fechas"])
        self.assertEqual(res["direccion"], e["direccion"])  # para recordarla

    def test_sin_respuesta_pide_la_direccion(self):
        from unittest import mock
        from core import wifi
        puerto = self._puerto_libre()  # nadie recibe
        with mock.patch.object(wifi, "_destinos", lambda p=None: [("127.0.0.1", puerto)]), \
             mock.patch.object(wifi, "DESCUBRIR_SEG", 0.6):
            with self.assertRaises(wifi.SinDescubrir):
                wifi.conectar("", "AAAAA-AAAAA", log=lambda m: None)
            self.assertEqual(wifi.descubrir(0.3), [])


class TestImagenes(unittest.TestCase):
    """Portadas y fotos del resumen del año (oEmbed de Spotify), con la red simulada."""
    T1, T2, AR = "0VjIjW4GlUZAMYd2vXMi3b", "4uLU6hMCjMI75M1A2tKUQC", "1Xyo4u8uXC1ZmMpatF05PJ"

    def setUp(self):
        import tempfile
        from unittest import mock
        from core import config, imagenes
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        for p in (mock.patch.object(config, "CACHE", Path(self.d.name)), mock.patch.object(imagenes, "PAUSA", 0),
                  mock.patch.dict("os.environ", {"CHRONIFY_WEB": ""})):
            p.start()
            self.addCleanup(p.stop)
        self.pedidas = []

    def red(self, url):
        import io
        from urllib.error import HTTPError
        self.pedidas.append(url)
        if "oembed" in url and self.T2 in url:
            raise HTTPError(url, 404, "no", {}, io.BytesIO(b""))
        if "oembed" in url and "track" in url:
            return json.dumps({"thumbnail_url": "https://image-cdn-ak.spotifycdn.com/image/ab67616d00001e028863bc11d2aa12b54f5aeb36"})
        if "oembed" in url:
            return json.dumps({"thumbnail_url": "https://image-cdn-fa.spotifycdn.com/image/ab6761610000517489d3ba07127dd8c954bcb70f"})
        return '<script>{"artists":[{"name":"Otro","uri":"spotify:artist:0000000000000000000000"},{"name":"The Weeknd","uri":"spotify:artist:%s"}]}</script>' % self.AR

    def test_portadas_fotos_y_cache(self):
        from unittest import mock
        from core import config, imagenes
        with mock.patch.object(imagenes, "_get", side_effect=self.red):
            r = imagenes.buscar([self.T1, self.T2, "no-es-un-id"], [("the weeknd", self.T1)])
        self.assertEqual(r["portadas"], {self.T1: "https://i.scdn.co/image/ab67616d0000b2738863bc11d2aa12b54f5aeb36"})  # 640 px
        self.assertEqual(r["artistas"], {"the weeknd": "https://i.scdn.co/image/ab6761610000e5eb89d3ba07127dd8c954bcb70f"})
        self.assertEqual((r["pendientes"], r["error"]), (0, None))
        self.assertEqual(len(self.pedidas), 4)  # 2 portadas + página de la canción + foto
        self.assertTrue(all(self.T1 in u or self.T2 in u or self.AR in u for u in self.pedidas))  # solo ids
        c = config.cache_json(imagenes.CACHE)
        self.assertEqual((c["t:" + self.T2], c["n:the weeknd"]), (imagenes.NO_HAY, self.AR))  # 404: no se vuelve a pedir
        with mock.patch.object(imagenes, "_get", side_effect=AssertionError("sin red")):
            self.assertEqual(imagenes.buscar([self.T1, self.T2], [("the weeknd", self.T1)])["portadas"], r["portadas"])

    def test_pocas_por_llamada_y_sin_red(self):
        from unittest import mock
        from urllib.error import URLError
        from core import config, imagenes
        with mock.patch.object(imagenes, "_get", side_effect=self.red):
            r = imagenes.buscar([self.T1], [("the weeknd", self.T1)], maximo=2)
        self.assertEqual((len(self.pedidas), r["pendientes"]), (2, 1))  # la foto, en la siguiente llamada
        config.save_cache(imagenes.CACHE, {})
        with mock.patch.object(imagenes, "_get", side_effect=URLError("sin conexión")):
            r = imagenes.buscar([self.T1, self.T2], [])
        self.assertEqual((r["portadas"], r["pendientes"]), ({}, 2))
        self.assertTrue(r["error"])
        self.assertEqual(config.cache_json(imagenes.CACHE), {})  # los fallos de red no se apuntan

    def test_web_sin_artistas(self):
        """En la web la página de la canción no deja CORS: solo portadas (los artistas, con iniciales)."""
        from unittest import mock
        from core import imagenes
        with mock.patch.dict("os.environ", {"CHRONIFY_WEB": "1"}), mock.patch.object(imagenes, "_get", side_effect=self.red):
            r = imagenes.buscar([self.T1], [("the weeknd", self.T1)])
        self.assertEqual((len(self.pedidas), r["artistas"], r["pendientes"]), (1, {}, 0))

    def test_tamano_grande(self):
        from core.imagenes import grande
        self.assertEqual(grande("https://x/y.jpg"), "https://x/y.jpg")
        self.assertEqual(grande(""), "")

    def test_respuesta_rara_se_reintenta_mas_tarde(self):
        """Una respuesta que no es la esperada (o un "" de antes) no deja la imagen como «no hay» para siempre."""
        import time
        from unittest import mock
        from core import config, imagenes
        raras = lambda url: "<html>espera un momento</html>"  # noqa: E731  ni JSON ni artista en la página
        with mock.patch.object(imagenes, "_get", side_effect=raras):
            r = imagenes.buscar([self.T1], [("the weeknd", self.T1)])
        self.assertEqual((r["portadas"], r["artistas"], r["pendientes"], r["error"]), ({}, {}, 0, None))
        c = config.cache_json(imagenes.CACHE)
        self.assertNotIn("t:" + self.T1, c)
        self.assertIn("f:t:" + self.T1, c)
        with mock.patch.object(imagenes, "_get", side_effect=AssertionError("aún no toca")):
            imagenes.buscar([self.T1], [("the weeknd", self.T1)])
        # pasadas las horas de espera se vuelve a preguntar y ahora sí sale
        with mock.patch.object(imagenes, "_get", side_effect=self.red), \
                mock.patch.object(imagenes.time, "time", return_value=time.time() + imagenes.REINTENTO + 1):
            r = imagenes.buscar([self.T1], [("the weeknd", self.T1)])
        self.assertTrue(r["portadas"] and r["artistas"])
        self.assertFalse([k for k in config.cache_json(imagenes.CACHE) if k.startswith("f:")])
        # un "" guardado por versiones anteriores tampoco cuenta como «no hay»
        config.save_cache(imagenes.CACHE, {"t:" + self.T1: ""})
        self.pedidas.clear()
        with mock.patch.object(imagenes, "_get", side_effect=self.red):
            self.assertTrue(imagenes.buscar([self.T1], [])["portadas"])
        self.assertEqual(len(self.pedidas), 1)

    def test_respuesta_cortada_es_fallo_de_red(self):
        import http.client
        from unittest import mock
        from core import config, imagenes
        with mock.patch.object(imagenes, "_get", side_effect=http.client.IncompleteRead(b"")):
            r = imagenes.buscar([self.T1], [])
        self.assertTrue(r["error"])
        self.assertEqual((r["pendientes"], config.cache_json(imagenes.CACHE)), (1, {}))

    def test_sincronizar_gana_el_dato(self):
        from core import imagenes
        mio = {"t:a": "", "t:b": imagenes.NO_HAY, "t:c": "https://i.scdn.co/image/c", "f:n:x": 5, "t:e": ""}
        otro = {"t:a": "https://i.scdn.co/image/a", "t:b": "https://i.scdn.co/image/b", "t:c": imagenes.NO_HAY,
                "n:x": "1Xyo4u8uXC1ZmMpatF05PJ", "f:t:d": 9, "t:e": imagenes.NO_HAY}
        j = imagenes.fusionar(mio, otro)
        self.assertEqual([j["t:a"], j["t:b"], j["t:c"], j["t:e"], j["f:t:d"]],
                         ["https://i.scdn.co/image/a", "https://i.scdn.co/image/b", "https://i.scdn.co/image/c",
                          imagenes.NO_HAY, 9])
        self.assertNotIn("f:n:x", j)  # ya tiene dato


class TestPreviews(unittest.TestCase):
    """Fragmentos de 30 s del resumen del año (búsqueda de iTunes), con la red simulada."""

    def setUp(self):
        import tempfile
        from unittest import mock
        from core import config, previews
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        for p in (mock.patch.object(config, "CACHE", Path(self.d.name)), mock.patch.object(previews, "PAUSA", 0)):
            p.start()
            self.addCleanup(p.stop)
        self.pedidas = []

    @staticmethod
    def r(artista, titulo, url):
        return {"kind": "song", "artistName": artista, "trackName": titulo, "previewUrl": url}

    def red(self, url):
        from urllib.parse import parse_qs, urlparse
        self.pedidas.append(url)
        term = parse_qs(urlparse(url).query)["term"][0]
        if "Queen" in term:
            return json.dumps({"results": [self.r("Queen Tribute Band", "Bohemian Rhapsody", "https://x/tributo.m4a"),
                                           self.r("Queen", "Bohemian Rhapsody (Live Aid)", "https://x/directo.m4a"),
                                           self.r("Queen", "Bohemian Rhapsody", "https://x/queen.m4a")]})
        if "Weeknd" in term:
            return json.dumps({"results": [self.r("The Weeknd & ROSALÍA", "Blinding Lights (Remix)", "https://x/remix.m4a")]})
        return json.dumps({"results": [self.r("Otro", "Otra", "https://x/otra.m4a")]})

    def test_elegir(self):
        from core.previews import clave, elegir
        res = json.loads(self.red("https://itunes.apple.com/search?term=Queen"))["results"]
        self.assertEqual(elegir(res, "Queen", "Bohemian Rhapsody - Remastered 2011"), "https://x/queen.m4a")
        self.assertEqual(elegir(res, "Queen", "Bohemian Rhapsody - Live Aid"), "https://x/directo.m4a")  # la misma versión
        self.assertEqual(elegir(res, "Freddie", "Bohemian Rhapsody"), "")  # artista distinto
        self.assertEqual(elegir([self.r("The Weeknd & ROSALÍA", "Blinding Lights (Remix)", "u")], "The Weeknd", "Blinding Lights"), "u")
        self.assertEqual(elegir([self.r("Weeknd Fans", "Blinding Lights", "u")], "The Weeknd", "Blinding Lights"), "")
        self.assertEqual(clave("Fleetwood Mac", "Don't Stop - 2004 Remaster"), "fleetwood mac|dont stop")
        self.assertEqual(clave("宇多田ヒカル", "First Love"), "宇多田ヒカル|first love")  # sin letras latinas: no se vacía

    def test_buscar_cache_y_pocas_por_llamada(self):
        from unittest import mock
        from core import config, previews
        cs = [["Queen", "Bohemian Rhapsody - Remastered 2011"], ["The Weeknd", "Blinding Lights"], ["Nadie", "Nada"],
              ["Queen", "Bohemian Rhapsody - Remastered 2011"]]
        with mock.patch.object(previews, "_get", side_effect=self.red):
            r = previews.buscar(cs, maximo=2)
            self.assertEqual((len(self.pedidas), r["pendientes"], r["error"]), (2, 1, None))
            r = previews.buscar(cs, maximo=2)
        self.assertEqual(len(self.pedidas), 3)
        self.assertEqual(r["previews"], {"Queen|Bohemian Rhapsody - Remastered 2011": "https://x/queen.m4a",
                                         "The Weeknd|Blinding Lights": "https://x/remix.m4a"})
        self.assertEqual(r["pendientes"], 0)
        self.assertEqual(config.cache_json(previews.CACHE)["nadie|nada"], "")  # no la tiene: no se vuelve a buscar
        self.assertTrue(all("term=" in u and "itunes.apple.com" in u for u in self.pedidas))  # solo artista y título
        with mock.patch.object(previews, "_get", side_effect=AssertionError("sin red")):
            self.assertEqual(previews.buscar(cs)["previews"], r["previews"])

    def test_sin_red_no_se_apunta(self):
        import http.client
        import io
        from unittest import mock
        from urllib.error import HTTPError, URLError
        from core import config, previews
        for fallo in (URLError("sin conexión"), HTTPError("u", 403, "límite", {}, io.BytesIO(b"")), http.client.IncompleteRead(b""),
                      lambda url: "<html>no es json</html>"):
            with mock.patch.object(previews, "_get", side_effect=fallo):
                r = previews.buscar([["Queen", "Bohemian Rhapsody"]])
            self.assertTrue(r["error"])
            self.assertEqual((r["previews"], r["pendientes"], config.cache_json(previews.CACHE)), ({}, 1, {}))

    def test_sincronizar(self):
        from core import previews
        self.assertEqual(previews.fusionar({"a|b": "", "c|d": "u1"}, {"a|b": "u2", "c|d": "", "e|f": ""}),
                         {"a|b": "u2", "c|d": "u1", "e|f": ""})
