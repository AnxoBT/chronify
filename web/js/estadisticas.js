// Pestaña Estadísticas: tarjetas, Resumen del año, evolución, países sin buscar
let ST = null;
async function cargarStats(silencioso = false) {  // silencioso: se queda lo de antes hasta tener lo nuevo (sin saltos)
  const sel = $("#stLista");
  cargarEscuchas();  // «Tus escuchas» (js/escuchas.js): aparte, no depende de la lista elegida
  if (!silencioso) $("#stCuerpo").replaceChildren(el("div", {className:"muted"}, "Calculando…"));
  try { ST = await api("/api/estadisticas" + (sel.value ? "?lista=" + encodeURIComponent(sel.value) : "")); }
  catch (e) { $("#stCuerpo").replaceChildren(el("div", {className:"error"}, "Error: " + e.message)); return; }
  if (ST.error) {  // sin listas: qué falta y cómo llegar ahí
    $("#stCuerpo").replaceChildren(E && !E.listas.length ? vacio("Primero carga tus listas en Ordenar.", "Ir a Ordenar", irAOrdenar)
      : el("div", {className:"error"}, ST.error));
    return;
  }
  sel.replaceChildren(...ST.listas.map(x => el("option", {value:x.nombre, selected:x.nombre === ST.lista},
    `${nombreLista(x.nombre)} (${fmt(x.n)})`)));
  vigilarArtistas();
  vigilarDiscos();
  const s = ST, r = s.resumen, out = [];
  // cifras grandes
  const heroe = (v, k) => el("div", {className:"hero"}, el("div", {className:"v"}, v), el("div", {className:"k"}, k));
  out.push(el("div", {className:"heroes"},
    heroe(fmt(r.canciones), "canciones"), heroe(fmt(r.artistas), "artistas"), heroe(fmt(Math.round(r.horas)) + " h", `de música (${(r.horas / 24).toLocaleString(LOCALE, { maximumFractionDigits: 1 })} días)`),
    heroe(fmt(Object.keys(s.paises).length), "países"), heroe(`${r.anio_max - r.anio_min} años`, `de música, de ${r.anio_min} a ${r.anio_max}`),
    heroe(String(r.anio_mediana), "año mediano"), heroe(r.duracion_media ? mmss(r.duracion_media) : "–", "duración media"),
    heroe(r.popularidad != null ? r.popularidad + "/100" : "–", "popularidad media")));
  const grid = el("div", {className:"st-grid"});
  out.push(grid);
  // cada tarjeta a su sitio (C.clave); al final se colocan por temas, las parecidas una al lado de otra
  const C = {};
  // línea temporal
  const cada = s.por_anio.length > 40 ? (MOVIL() ? 10 : 5) : s.por_anio.length > 20 ? (MOVIL() ? 5 : 2) : 1;
  C.tiempo = (ancho(tarjeta("Tu música en el tiempo", `Canciones por año de la fecha real (${TACTIL ? "toca" : "pasa el ratón por"} una barra para ver las más conocidas de ese año)`,
    barrasV(s.por_anio.map(d => ({x: d.anio % cada === 0 ? String(d.anio) : "", n:d.n,
      tip:[el("b", {}, `${d.anio} · ${fmt(d.n)} canciones`), ...d.ejemplos.map(e => el("div", {className:"muted"}, e))]})), {alto:220}),
    el("div", {className:"leyenda", style:"margin-top:10px"}, ...s.por_decada.map(d => el("span", {}, el("b", {style:"color:var(--text)"}, d.decada), ` ${fmt(d.n)} (${Math.round(100 * d.n / r.canciones)} %)`))))));
  // mapa
  const [svgMapa, leyMapa] = await mapa(s.paises);
  const ranking = Object.entries(s.paises).sort((a, b) => b[1].n - a[1].n);
  const conPais = ranking.reduce((x, [, d]) => x + d.n, 0);
  C.mapa = (ancho(tarjeta("De dónde es tu música", `País de origen del artista principal (MusicBrainz). ${fmt(conPais)} de ${fmt(r.canciones)} canciones con país conocido.`,
    svgMapa, leyMapa,
    el("div", {className:"cols2", style:"margin-top:12px"},
      el("div", {}, el("div", {className:"sub"}, "Ranking de países"), hbar(ranking.slice(0, 15).map(([c, d]) => ({nombre:nombrePais(c), n:d.n,
        extra:`${d.artistas} art.`, tip:[el("b", {}, nombrePais(c)), ...d.top.map(a => el("div", {}, `${a.nombre} (${a.n})`))]})))),
      el("div", {}, el("div", {className:"sub"}, `Artistas sin país (${fmt(s.sin_pais.length)}) · corrige o completa a mano con el código de 2 letras`),
        sinPais(s.sin_pais))))));
  // artistas
  C.artistas = (tarjeta("Tus artistas", "Más canciones en la lista (cuenta también las colaboraciones)",
    hbar(s.top_artistas.map(a => ({nombre:a.nombre, n:a.n, extra:[a.pais ? nombrePais(a.pais) : "", a.desde ? (a.desde === a.hasta ? a.desde : `${a.desde}–${a.hasta}`) : ""].filter(Boolean).join(" · "),
      tip:[el("b", {}, `${a.nombre} · ${a.n} canciones`), el("div", {className:"muted"}, a.canciones.join(" · ") + (a.n > a.canciones.length ? " …" : ""))]})))));
  const tipos = s.tipos.filter(t => t.nombre !== "Sin dato"), sinTipo = (s.tipos.find(t => t.nombre === "Sin dato") || {}).n || 0;
  C.quien = (tarjeta("Quién canta", `Artista principal: solista o grupo, y mujer u hombre en solistas${sinTipo ? ` · ${fmt(sinTipo)} canciones sin dato todavía` : ""}`,
    hbar(tipos), el("div", {style:"height:12px"}),
    s.genero_artista.length ? hbar(s.genero_artista, {color:"var(--s2)"}) : "",
    el("div", {className:"sub", style:"margin-top:14px"}, "Solistas por década"),
    leyenda(s.genero_por_decada.series.map(x => x.nombre).slice(0, 2), SERIES),
    apiladas(s.genero_por_decada.decadas.map(d => d.slice(2)), s.genero_por_decada.series.slice(0, 2), SERIES, {alto:200, W:440})));
  if (s.edad) C.edad = (tarjeta("Edad del artista al sacar la canción", `Media: ${s.edad.media} años (${fmt(s.edad.n)} canciones de solistas con fecha de nacimiento)`,
    barrasV(s.edad.hist.map(d => ({x:`${d.desde}`, n:d.n, tip:[el("b", {}, `${d.desde}–${d.desde + 4} años`), `${fmt(d.n)} canciones`]})), {alto:190, W:440}),
    el("div", {className:"cols2", style:"margin-top:10px"},
      el("div", {}, el("div", {className:"sub"}, "Los más jóvenes"), el("ul", {className:"lista-mini"}, ...s.edad.jovenes.map(p => pistaLi(p, p => `${p.edad} años`)))),
      el("div", {}, el("div", {className:"sub"}, "Los más veteranos"), el("ul", {className:"lista-mini"}, ...s.edad.mayores.map(p => pistaLi(p, p => `${p.edad} años`)))))));
  // géneros
  C.generos_dec = (tarjeta("Tus listas de género por década", "Cuántas canciones de cada lista de género hay en cada década",
    calor(s.generos_listas.filas.map(f => ({nombre:`${f.nombre} (${fmt(f.n)})`, valores:f.valores})), s.generos_listas.decadas.map(d => d.slice(2)))));
  const gmax = Math.max(1, ...s.generos_spotify.map(d => d.n)), gmit = Math.ceil(s.generos_spotify.length / 2);
  C.generos = ancho(tarjeta("Géneros según Spotify", `Los 25 más frecuentes de ${fmt(s.generos_spotify_total)} géneros distintos (por artista)`,
    el("div", {className:"cols2 ancha"}, hbar(s.generos_spotify.slice(0, gmit), {max:gmax}), hbar(s.generos_spotify.slice(gmit), {max:gmax}))));
  C.nicho = (tarjeta("Lo más de nicho", s.nicho
      ? `Oyentes de tus artistas en ListenBrainz (la comunidad de MusicBrainz). Mediana: ${fmt(s.nicho.mediana)} · ${s.nicho.pct_nicho} % tienen menos de 1.000 oyentes (${fmt(s.nicho.con_dato)} de ${fmt(s.nicho.total)} artistas con dato).`
      : "Pulsa «Buscar en MusicBrainz» arriba para saber cuántos oyentes tiene cada artista.",
    s.nicho ? el("div", {}, el("div", {className:"sub"}, "Los artistas menos escuchados que tienes"),
      hbar(s.nicho.artistas.map(a => ({nombre:a.nombre, n:a.oyentes, extra:a.ej,
        tip:[el("b", {}, a.nombre), `${fmt(a.oyentes)} oyentes en ListenBrainz · ${a.n} canción${a.n > 1 ? "es" : ""} en la lista`]})), {color:"var(--s3)"}),
      el("div", {className:"sub", style:"margin-top:14px"}, "Los más escuchados que tienes"),
      hbar(s.nicho.famosos.map(a => ({nombre:a.nombre, n:a.oyentes})), {color:"var(--s1)"}),
      el("div", {className:"sub", style:"margin-top:14px"}, "Los géneros más raros de tu música"),
      el("ul", {className:"lista-mini"}, ...s.nicho.generos.map(g => el("li", {}, el("b", {}, g.nombre),
        el("span", {className:"muted"}, ` · ${g.n} canción${g.n > 1 ? "es" : ""} · ${g.ej}`))))) : ""));
  if (s.idiomas.series.length) C.general_dec = ((tarjeta("Listas de la general por década", "Canciones de cada lista que forma la lista general según la década de la canción",
    leyenda(s.idiomas.series.map(x => `${x.nombre} (${fmt(x.n)})`), SERIES), apiladas(s.idiomas.decadas, s.idiomas.series, SERIES, {alto:200, W:440}))));
  // sonido
  if (s.audio) {
    const a = s.audio;
    C.animo = (ancho(tarjeta("El ánimo de tu música", `Cada punto es una canción: alegría (valencia) y energía según Spotify. Media: alegría ${Math.round(a.medias.valencia * 100)}, energía ${Math.round(a.medias.energia * 100)}, bailable ${Math.round(a.medias.bailable * 100)}.`,
      animo(a.puntos))));
    C.ritmo = (tarjeta("Ritmo", `BPM (pulsaciones por minuto). Media: ${a.bpm_medio} BPM`,
      barrasV(a.bpm.map(d => ({x:String(d.desde), n:d.n, tip:[el("b", {}, `${d.desde}–${d.desde + 9} BPM`), `${fmt(d.n)} canciones`]})), {alto:190, cada:2, W:440})));
    C.tonos = (tarjeta("Tonalidades", s.modo ? `Mayor ${Math.round(100 * s.modo.mayor / (s.modo.mayor + s.modo.menor))} % · menor ${Math.round(100 * s.modo.menor / (s.modo.mayor + s.modo.menor))} %` : "",
      hbar(s.tonalidades, {color:"var(--s1)"})));
    C.animo_dec = (ancho(tarjeta("Cómo ha cambiado el ánimo por década", "Media de alegría, energía y lo bailable de tus canciones de cada década (0–100)",
      calor([["Alegría", "valencia"], ["Energía", "energia"], ["Bailable", "bailable"]].map(([n, k]) => ({nombre:n, valores:a.animo_por_decada.map(d => Math.round(d[k] * 100))})),
        a.animo_por_decada.map(d => d.decada.slice(2)), {tip:(f, i, v) => [el("b", {}, `${f.nombre} · ${a.animo_por_decada[i].decada}`), `${v}/100`]}))));
    C.records = (ancho(tarjeta("Récords de sonido", "",
      el("div", {className:"curios"}, ...Object.entries(a.extremos).map(([k, ps]) => el("div", {className:"curio"}, el("div", {className:"k"}, k),
        el("ul", {className:"lista-mini", style:"margin-top:6px"}, ...ps.slice(0, 3).map(p => pistaLi(p, k.includes("BPM") ? (p => `${Math.round(p.v)} BPM`) : (p => `${Math.round(p.v * 100)}`))))))))));
  }
  // popularidad y duración
  C.mainstream = (tarjeta("Mainstream o joyas ocultas", "Popularidad actual en Spotify (0–100) de tus canciones",
    barrasV(s.popularidad.hist.map(d => ({x:String(d.desde), n:d.n, tip:[el("b", {}, `${d.desde}–${d.desde + 9}`), `${fmt(d.n)} canciones`]})), {alto:180, W:440}),
    el("div", {className:"cols2", style:"margin-top:10px"},
      el("div", {}, el("div", {className:"sub"}, "Las más populares"), el("ul", {className:"lista-mini"}, ...s.popularidad.mainstream.map(p => pistaLi(p, p => p.v)))),
      el("div", {}, el("div", {className:"sub"}, "Joyas ocultas"), el("ul", {className:"lista-mini"}, ...s.popularidad.joyas.map(p => pistaLi(p, p => p.v)))))));
  C.duracion = (tarjeta("Duración", "Duración media de tus canciones de cada década",
    barrasV(s.duracion.por_decada.map(d => ({x:d.decada.slice(2), n:d.seg, tip:[el("b", {}, d.decada), `media ${mmss(d.seg)}`]})), {alto:180, formatoY:mmss, W:440}),
    el("div", {className:"cols2", style:"margin-top:10px"},
      el("div", {}, el("div", {className:"sub"}, "Las más largas"), el("ul", {className:"lista-mini"}, ...s.duracion.largas.map(p => pistaLi(p, p => mmss(p.v))))),
      el("div", {}, el("div", {className:"sub"}, "Las más cortas"), el("ul", {className:"lista-mini"}, ...s.duracion.cortas.map(p => pistaLi(p, p => mmss(p.v))))))));
  // discos
  const discos = s.discos ? tarjetasDiscos(s.discos) : [];
  // cuándo añades música
  if (s.anadidas) {
    const ad = s.anadidas, cadaM = MOVIL() ? (ad.meses.length > 36 ? 12 : 6) : ad.meses.length > 36 ? 6 : 3;
    C.anadidas = (ancho(tarjeta("Cuándo añades música", `Fecha de añadido en las listas que no se reordenan (conservan el histórico). Edad media de la canción al añadirla: ${ad.edad_media} años · ${ad.nuevas_pct} % las añadiste el mismo año o el siguiente de salir.`,
      el("div", {className:"sub"}, "Canciones añadidas cada mes"),
      barrasV(ad.meses.map((m, i) => ({x: i % cadaM === 0 ? m.mes.slice(2).replace("-", "/") : "", n:m.n,
        tip:[el("b", {}, m.mes), `${fmt(m.n)} añadidas · ${fmt(m.total)} en total`]})), {alto:170}),
      el("div", {className:"sub", style:"margin-top:12px"}, "Total acumulado"),
      barrasV(ad.meses.map((m, i) => ({x: i % cadaM === 0 ? m.mes.slice(2).replace("-", "/") : "", n:m.total,
        tip:[el("b", {}, m.mes), `${fmt(m.total)} canciones en total`]})), {alto:130, color:"var(--s1)"}),
      el("div", {className:"sub", style:"margin-top:12px"}, "Día y hora a la que añades canciones"),
      calor((IDIOMA === "en" ? ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]  // "mar" sería también marzo
        : ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]).map((d, i) => ({nombre:d, valores:ad.calor[i]})),
        [...Array(24).keys()].map(h => h % 3 === 0 ? String(h) : ""),
        {tip:(f, h, v) => [el("b", {}, `${f.nombre} de ${h}:00 a ${h}:59`), `${fmt(v)} canciones`]}))));
  }
  // resumen del año (según lo que añadiste cada año) + evolución mes a mes de la colección
  const anios = Object.keys(s.anios || {});
  if (anios.length) C.anio = ancho(tuAnio(s, anios));
  C.evolucion = ancho(tarjeta("Cómo cambia tu colección", "", evolucionTabla(s.evolucion || [])));
  // curiosidades
  C.curios = (ancho(tarjeta("Curiosidades", "",
    el("div", {className:"curios"}, ...s.curiosidades.slice(0, Math.floor(s.curiosidades.length / 4) * 4).map(c => el("div", {className:"curio"}, el("div", {className:"k"}, c.t),
      el("div", {className:"v"}, c.id ? enlaceSpotify("track", c.id, c.v) : c.v),
      c.d ? el("div", {className:"d"}, c.d) : ""))))));
  // por temas: el resumen del año primero; luego cuándo es, quién y de dónde, cómo suena, popularidad, discos y cuándo la añades
  const SECC = [["", ["anio"]],
    ["Cuándo es tu música", ["tiempo", "general_dec", "generos_dec", "edad", "duracion"]],
    ["Quién y de dónde", ["mapa", "artistas", "quien"]],
    ["Cómo suena", ["animo", "animo_dec", "ritmo", "tonos", "records"]],
    ["Popularidad y géneros", ["mainstream", "nicho", "generos"]],
    ["Tus discos", discos],
    ["Cuándo la añades", ["anadidas", "evolucion"]],
    ["", ["curios"]]];
  for (const [t, ks] of SECC) {
    const xs = ks.map(k => typeof k === "string" ? C[k] : k).filter(Boolean);
    if (!xs.length) continue;
    if (t) grid.append(el("h3", {className:"st-sec ancho"}, t));
    // sin huecos: si una tarjeta de media anchura se queda sola en su fila, ocupa la fila entera
    let suelta = 0;
    xs.forEach((x, i) => {
      if (x.classList.contains("ancho")) return;
      if (suelta) { suelta = 0; return; }
      const sig = xs[i + 1];
      if (!sig || sig.classList.contains("ancho")) ancho(x); else suelta = 1;
    });
    grid.append(...xs);
  }
  $("#stCuerpo").replaceChildren(...out);
}
$("#stLista").onchange = cargarStats;

let ANIO_ELEGIDO = null;
function tuAnio(s, anios) {
  // por defecto el año en curso si ya has añadido algo; si no, el último con datos
  const actual = String(new Date().getFullYear());
  if (!ANIO_ELEGIDO || !s.anios[ANIO_ELEGIDO]) ANIO_ELEGIDO = s.anios[actual] ? actual : anios[anios.length - 1];
  const caja = tarjeta("Resumen del año", "Lo que añadiste a tus listas cada año: artistas, países, géneros y décadas que descubriste");
  const pintar = () => {
    const a = s.anios[ANIO_ELEGIDO], y = Number(ANIO_ELEGIDO);
    pedirImagenes(a);  // portadas y fotos para cuando abra la historia (en segundo plano)
    const chips = el("div", {className:"row", style:"margin-bottom:12px"}, ...anios.map(x => el("button",
      {className: x === ANIO_ELEGIDO ? "pri mini" : "mini", onclick: () => { ANIO_ELEGIDO = x; pintar(); }}, x)),
      el("button", {className:"pri", style:"margin-left:auto", onclick: () => verHistoria(a, y)}, `▶ Ver tu ${y}`));
    const heroe = (v, k) => el("div", {className:"hero"}, el("div", {className:"v"}, v), el("div", {className:"k"}, k));
    const cancion = (k, p, extra) => el("div", {className:"curio"}, el("div", {className:"k"}, k),
      el("div", {className:"v"}, enlaceSpotify("track", p.id, p.t)),
      el("div", {className:"d"}, extra));
    const M = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
    const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
    caja.replaceChildren(caja.firstChild, caja.children[1], chips,
      el("div", {className:"heroes cuatro"},
        heroe(fmt(a.n), "canciones añadidas"), heroe(fmt(Math.round(a.minutos / 60)) + " h", "de música nueva"),
        heroe(fmt(a.n_nuevos_artistas), "artistas que descubriste"), heroe(fmt(a.nuevos_paises.length), "países nuevos"),
        heroe(fmt(a.n_nuevos_generos), "géneros nuevos"), heroe(fmt(a.dias_activos), "días con canciones nuevas"),
        heroe(a.dia.fecha, `el día que más añadiste: ${fmt(a.dia.n)}`), heroe(a.dia_semana.nombre, "tu día de la semana para añadir")),
      el("div", {className:"cols2"},
        el("div", {}, el("div", {className:"sub"}, "Los artistas que más añadiste"), hbar(a.artistas)),
        el("div", {}, el("div", {className:"sub"}, `Mes a mes (el que más: ${a.mes.nombre}, ${fmt(a.mes.n)})`),
          barrasV(a.por_mes.map((n, i) => ({x:M[i], n, tip:[el("b", {}, `${M[i]} ${y}`), `${fmt(n)} canciones`]})), {alto:170, W:440}))),
      el("div", {className:"cols2", style:"margin-top:14px"},
        el("div", {}, el("div", {className:"sub"}, "De qué décadas eran"), hbar(a.decadas.map(d => ({nombre:d.decada, n:d.n})), {color:"var(--s1)"})),
        el("div", {}, el("div", {className:"sub"}, "A qué listas de género fueron"), hbar(a.generos, {color:"var(--s2)"}),
          a.generos_spotify.length ? el("div", {className:"sub", style:"margin-top:14px"}, "Géneros de Spotify que más añadiste") : "",
          a.generos_spotify.length ? hbar(a.generos_spotify, {color:"var(--s3)"}) : "",
          el("div", {className:"sub", style:"margin-top:14px"}, "Descubrimientos"),
          el("div", {className:"small"}, a.nuevos_artistas.length ? "Artistas: " + a.nuevos_artistas.join(", ") + (a.n_nuevos_artistas > a.nuevos_artistas.length ? "…" : "") : ""),
          el("div", {className:"small", style:"margin-top:4px"}, a.nuevos_paises.length ? "Países: " + a.nuevos_paises.map(nombrePais).join(", ") : "Ningún país nuevo"),
          el("div", {className:"small", style:"margin-top:4px"}, a.nuevos_generos.length ? "Géneros: " + a.nuevos_generos.join(", ") + (a.n_nuevos_generos > a.nuevos_generos.length ? "…" : "") : "Ningún género nuevo"))),
      el("div", {style:"margin-top:14px"}, el("div", {className:"sub"}, "Cada mes: el artista que más añadiste y la canción más conocida de las nuevas"),
        el("div", {style:"overflow-x:auto"}, el("table", {}, el("thead", {}, el("tr", {}, ...["Mes", "Canciones", "Artista del mes", "Canción del mes"].map(h => el("th", {}, h)))),
          el("tbody", {}, ...a.cada_mes.map(m => el("tr", {}, el("td", {}, MESES[m.mes - 1]), el("td", {}, fmt(m.n)),
            el("td", {}, m.artista ? `${m.artista} (${fmt(m.n_artista)})` : "–"), el("td", {}, enlaceSpotify("track", m.cancion.id, m.cancion.t)))))))),
      el("div", {className:"curios", style:"margin-top:14px"},
        cancion("La primera que añadiste", a.primera, a.primera.d), cancion("La última", a.ultima, a.ultima.d),
        a.antigua ? cancion("La más antigua que añadiste", a.antigua, String(a.antigua.anio)) : "",
        a.reciente ? cancion("La más nueva que añadiste", a.reciente, `${a.reciente.anio} · ${fmt(a.del_anio)} salieron ese año o el anterior`) : ""));
  };
  pintar();
  return caja;
}

// Portadas y fotos del resumen del año: el servidor las saca del oEmbed público de Spotify (core/imagenes.py,
// sin cuenta) unas pocas cada vez; aquí se piden hasta que no falte ninguna. Sin red o sin imagen: iniciales.
// Si falla la red se vuelve a probar un poco después (3 veces) y, si sigue, la próxima vez que se abra el resumen.
const IMG = {portadas:{}, artistas:{}, pidiendo:null, hechas:new Set()};
function clavesImagenes(a) {
  const pistas = [a.cancion_anio.id, ...(a.canciones_top || []).map(c => c.id), ...(a.discos || []).map(d => d.pista),
    a.antigua && a.antigua.id, a.reciente && a.reciente.id, ...(a.decadas || []).map(d => d.pista),
    ...(a.cada_mes || []).filter(m => m.n === a.mes.n).map(m => m.cancion.id)].filter(Boolean);
  const deMes = (a.cada_mes || []).filter(m => m.n === a.mes.n && m.artista && m.pista_artista).map(m => [m.artista, m.pista_artista]);
  return {pistas, artistas:[...(a.artistas || []).slice(0, 5).filter(x => x.pista).map(x => [x.nombre, x.pista]), ...deMes]};
}
function pedirImagenes(a) {
  const q = clavesImagenes(a), k = JSON.stringify(q);
  if (IMG.hechas.has(k)) return Promise.resolve();
  if (IMG.pidiendo) return IMG.pidiendo.then(() => pedirImagenes(a));
  IMG.pidiendo = pedirPoco("/api/imagenes", q, r => {
    Object.assign(IMG.portadas, r.portadas);
    Object.assign(IMG.artistas, r.artistas);
    if (window.refrescarFotos) window.refrescarFotos();
  }).then(hecho => { if (hecho) IMG.hechas.add(k); }).finally(() => { IMG.pidiendo = null; });
  return IMG.pidiendo;
}
// pide `url` hasta que el servidor diga que no queda nada (pendientes: 0) → true; con fallos de red espera y
// reintenta (4 s, 8 s, 12 s) → false si no lo consigue (se vuelve a intentar la próxima vez)
async function pedirPoco(url, q, cada) {
  let fallos = 0;
  for (let vuelta = 0; vuelta < 40; vuelta++) {
    let r = null;
    try { r = await api(url, q); } catch (e) {}
    if (r) {
      cada(r);
      if (!r.pendientes) return true;
      if (!r.error) { fallos = 0; continue; }
    }
    if (++fallos > 3) return false;
    await new Promise(ok => setTimeout(ok, 4000 * fallos));
  }
  return false;
}

// Música del resumen: un fragmento de 30 s de la canción de cada pantalla (core/previews.py, búsqueda pública de
// iTunes, sin cuenta). Clave "artista|título" (tal cual van en a.musica); solo se piden las de las pantallas que se ven.
const MUSICA = {url:{}, hechas:new Set(), pidiendo:null};
function pedirMusica(canciones) {
  const k = JSON.stringify(canciones);
  if (!canciones.length || MUSICA.hechas.has(k)) return Promise.resolve();
  if (MUSICA.pidiendo) return MUSICA.pidiendo.then(() => pedirMusica(canciones));
  MUSICA.pidiendo = pedirPoco("/api/previews", {canciones}, r => {
    Object.assign(MUSICA.url, r.previews);
    if (window.refrescarMusica) window.refrescarMusica();
  }).then(hecho => { if (hecho) MUSICA.hechas.add(k); }).finally(() => { MUSICA.pidiendo = null; });
  return MUSICA.pidiendo;
}
const SILENCIO = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQAAAAA=";
const urlImagen = k => k ? (k[0] === "t" ? IMG.portadas[k.slice(2)] : IMG.artistas[k.slice(2)]) || "" : "";
// la imagen entra encima de las iniciales cuando ya ha cargado (si falla, se quedan las iniciales)
function ponerFoto(caja) {
  if (caja.dataset.puesta) return;
  const url = urlImagen(caja.dataset.foto);
  if (!url) return;
  caja.dataset.puesta = "1";
  const img = el("img", {alt:"", crossOrigin:"anonymous", decoding:"async", draggable:false});
  img.onload = () => caja.classList.add("con-img");
  // si falla (red del móvil a medias…) se reintenta al rato, hasta 3 veces; luego se quedan las iniciales
  img.onerror = () => {
    img.remove();
    const n = Number(caja.dataset.fallos || 0) + 1;
    caja.dataset.fallos = n;
    if (n <= 3) setTimeout(() => { delete caja.dataset.puesta; if (caja.isConnected) ponerFoto(caja); }, 3000 * n);
  };
  img.src = url;
  caja.append(img);
}

// Resumen del año a pantalla completa: una idea por pantalla, avanza sola cada 7 s (barras arriba).
// Tocar el tercio izquierdo = atrás, el resto = adelante; mantener pulsado = pausa. Flechas/espacio y Esc o ✕ para cerrar.
// Música (MUSICA): cada pantalla tiene su canción (m: id); si no hay fragmento sigue la de antes. Arranca con el toque
// que abre la historia, funde al cambiar, se pausa al mantener pulsado, al cerrar y en segundo plano; 🔊/🔇 arriba.
// Los textos van en nodos aparte de las cifras para que idioma.js los traduzca tal cual. Portadas y fotos: ver IMG;
// mientras no hay (o sin red) se dibujan con el nombre (color e iniciales). Fondo: la portada difuminada si la hay.
const PERFILES = {
  explorador: ["Espíritu explorador", "Este año fuiste a por artistas que no conocías."],
  fiel: ["Fidelidad total", "Pocos artistas, muchas canciones: sabes lo que te gusta."],
  eclectico: ["Oído ecléctico", "Saltas de un género a otro sin despeinarte."],
  nostalgico: ["Alma nostálgica", "Lo tuyo son las canciones de hace décadas."],
  al_dia: ["Siempre al día", "Añades las canciones casi en cuanto salen."],
};
// centro del trozo más grande de un país (path con coordenadas absolutas de mundo.json)
function centroPais(d) {
  if (!d) return null;
  let mejor = null;
  for (const trozo of d.split("M")) {
    const n = trozo.match(/-?\d+(?:\.\d+)?/g);
    if (n && (!mejor || n.length > mejor.length)) mejor = n;
  }
  if (!mejor || mejor.length < 2) return null;
  const xs = mejor.filter((_, k) => k % 2 === 0).map(Number), ys = mejor.filter((_, k) => k % 2).map(Number);
  return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
}

function verHistoria(a, y) {
  const QUIETO = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  const M = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  const tono = t => [...String(t)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 360, 7);
  const iniciales = t => String(t).replace(/\(.*?\)|\[.*?\]/g, "").split(/\s+/).filter(w => /\w/.test(w)).slice(0, 2).map(w => [...w][0].toUpperCase()).join("");
  const redondo = (x, d = 1) => Math.round(x * 10 ** d) / 10 ** d;
  pedirImagenes(a);
  // cifra que sube desde 0 al abrir la pantalla (solo el número: el texto va en otro nodo)
  // anio: sin separador de miles (1958, no 1.958)
  const num = (n, d = 0, anio = false) => {
    const e = el("span", {className:"h-num"}, anio ? String(QUIETO ? n : 0) : fmt(QUIETO ? n : 0));
    Object.assign(e.dataset, {n, d, anio: anio ? 1 : ""});
    return e;
  };
  const pre = t => el("div", {className:"h-pre"}, t), post = t => el("div", {className:"h-post"}, t);
  const grande = (...v) => el("div", {className:"h-grande"}, ...v);
  const titular = (...v) => el("div", {className:"h-grande texto"}, ...v);
  const cifra = (n, t, d = 0) => el("div", {className:"h-d"}, el("b", {}, num(n, d)), " ", el("span", {}, t));
  const cancion = p => enlaceSpotify("track", p.id, p.titulo || p.t);
  // imagen con iniciales debajo: clave "t:<id canción>" (portada) o "a:<artista>" (foto)
  const foto = (k, texto, clase) => {
    const c = el("div", {className:`h-foto ${clase}`, style:`--h:${tono(texto)}`}, el("span", {className:"h-ini"}, iniciales(texto) || "♪"));
    c.dataset.foto = k;
    ponerFoto(c);
    return c;
  };
  const portada = (p, clase = "h-portada") => foto("t:" + (p.id || p.pista), p.titulo || p.nombre || p.t, clase);
  const caraArtista = (x, clase = "h-cara") => foto("a:" + x.nombre, x.nombre, clase);
  const chips = xs => el("div", {className:"h-chips"}, ...xs.map(g => el("span", {}, g)));
  const generos = a.generos_spotify.length ? a.generos_spotify : a.generos;  // de Spotify o, si no hay, tus listas de género
  const nMes = MESES.indexOf(a.mes.nombre) + 1, mesTop = a.cada_mes.find(m => m.mes === nMes);
  const dec = a.decadas.length ? a.decadas.reduce((x, d) => d.n > x.n ? d : x) : null;
  const ahora = new Date(), enCurso = y === ahora.getFullYear();
  const semanas = (enCurso ? Math.max(1, (ahora - new Date(y, 0, 1)) / 864e5) : 365) / 7;
  const horas = a.minutos / 60;
  const top5 = a.artistas.slice(0, 5).reduce((x, b) => x + b.n, 0);
  const tops = a.canciones_top || [], discos = a.discos || [];
  const perfil = a.personalidad && PERFILES[a.personalidad.tipo];
  const datoPerfil = !a.personalidad ? null : {
    explorador: () => cifra(Math.round(100 * a.n_nuevos_artistas / Math.max(1, a.n_artistas)), "% de tus artistas eran nuevos"),
    fiel: () => cifra(Math.round(100 * top5 / a.n), "% de tus canciones son de tus 5 artistas favoritos"),
    eclectico: () => cifra(a.n_generos, "géneros distintos"),
    nostalgico: () => cifra(a.edad_media, "años de media tenían tus canciones al añadirlas", 1),
    al_dia: () => cifra(a.del_anio, "canciones recién salidas"),
  }[a.personalidad.tipo];
  // una punta del viaje en el tiempo: portada grande a la izquierda; a la derecha el año enorme, título (2 líneas) y artista
  const tiempo = (k, p) => p ? el("div", {className:"h-tiempo"}, portada(p, "h-tiempo-portada"),
    el("div", {className:"h-tiempo-txt"}, el("div", {className:"h-tiempo-k"}, k), el("div", {className:"h-anio"}, num(p.anio, 0, true)),
      el("div", {className:"h-tiempo-t"}, enlaceSpotify("track", p.id, p.titulo || p.t)), p.artista ? el("div", {className:"h-tiempo-a"}, p.artista) : "")) : "";
  const dato = (v, k) => el("div", {className:"h-dato"}, el("b", {}, v), el("span", {}, k));
  // anillo animado (días con canciones nuevas de los del año): el trazo se dibuja al abrir la pantalla (.lista)
  const anillo = (parte, total) => {
    const C = 2 * Math.PI * 52, f = Math.max(0, Math.min(1, parte / Math.max(1, total)));
    return el("div", {className:"h-anillo"}, sv("svg", {viewBox:"0 0 120 120"},
      sv("circle", {cx:60, cy:60, r:52, class:"pista"}),
      sv("circle", {cx:60, cy:60, r:52, class:"lleno", style:`--c:${C};--f:${C * (1 - f)}`, transform:"rotate(-90 60 60)"})),
      el("div", {}, el("b", {}, num(parte)), el("span", {}, "días con canciones nuevas")));
  };
  // icono grande del perfil (SVG de trazo)
  const ICONOS = {
    explorador: () => [sv("circle", {cx:50, cy:50, r:38}), sv("path", {d:"M50 22 L60 50 L50 78 L40 50 Z", class:"relleno"}), sv("circle", {cx:50, cy:50, r:4})],
    fiel: () => [sv("path", {d:"M50 82 C18 60 12 42 24 30 C34 20 46 24 50 34 C54 24 66 20 76 30 C88 42 82 60 50 82 Z", class:"relleno"})],
    eclectico: () => [sv("circle", {cx:38, cy:40, r:22}), sv("circle", {cx:62, cy:40, r:22}), sv("circle", {cx:50, cy:62, r:22})],
    nostalgico: () => [sv("circle", {cx:50, cy:50, r:38}), sv("circle", {cx:50, cy:50, r:26}), sv("circle", {cx:50, cy:50, r:8, class:"relleno"})],
    al_dia: () => [sv("path", {d:"M56 12 L26 56 H48 L42 88 L74 42 H52 Z", class:"relleno"})],
  };
  const desdeInicio = enCurso ? Math.max(1, Math.round((ahora - new Date(y, 0, 1)) / 864e5)) : (y % 4 ? 365 : 366);
  // fondo difuminado: la primera de esas canciones que ya tenga portada (si ninguna, la primera: puede llegar luego)
  const fondoDe = (...ps) => { const k = ps.filter(Boolean).map(p => "t:" + (p.id || p.pista)); return k.find(urlImagen) || k[0] || null; };
  // mosaico del fondo de la portada y del cartel: portadas de las más conocidas y de los discos (sin repetir)
  const mosaico = [...new Map([a.cancion_anio, ...tops, ...discos.map(d => ({id:d.pista, titulo:d.nombre}))].map(p => [p.id, p])).values()];

  // pantallas: {g: colores de fondo (h-g0…5), fondo: imagen difuminada detrás ("t:id" / "a:nombre"), c: contenido}
  const D = [
    {g:0, m:(tops[1] || a.cancion_anio).id, capa: () => el("div", {className:"h-collage"}, ...Array.from({length:30}, (_, k) => portada(mosaico[k % mosaico.length], "h-tesela"))),
      c: () => [pre("Resumen del año"), grande(String(y)), post("Lo que añadiste a tus listas, canción a canción"),
      el("div", {className:"h-pista"}, "Toca para avanzar · mantén pulsado para pausar")]},
    {g:1, m:(tops[2] || tops[1] || a.cancion_anio).id, c: () => [pre("Este año añadiste"), grande(num(a.n)), post("canciones nuevas a tus listas"),
      el("div", {className:"h-cifras"}, anillo(a.dias_activos, desdeInicio),
        el("div", {className:"h-datos"},
          dato(el("span", {}, num(horas >= 2 ? Math.round(horas) : a.minutos), horas >= 2 ? " h" : " min"), "de música nueva"),
          dato(num(redondo(a.n / semanas), 1), "canciones por semana de media"),
          dato(num(a.n_artistas), "artistas distintos en total")))]},
    a.artistas.length && {g:2, m:a.artistas[0].pista, fondo:"a:" + a.artistas[0].nombre, c: () => [pre("Tu artista del año"),
      caraArtista(a.artistas[0], "h-cara grande"), titular(a.artistas[0].nombre), cifra(a.artistas[0].n, "canciones añadidas"),
      a.artistas.length > 1 ? el("ol", {className:"h-ranking", start:2}, ...a.artistas.slice(1, 5).map(x => el("li", {},
        caraArtista(x), el("span", {}, x.nombre), el("b", {}, num(x.n))))) : "",
      el("div", {className:"h-d"}, el("b", {}, num(a.n_nuevos_artistas)), " ", el("span", {}, "artistas que descubriste"))]},
    {g:5, m:a.cancion_anio.id, fondo:"t:" + a.cancion_anio.id, c: () => [pre("Tu canción del año"), portada(a.cancion_anio, "h-portada"),
      el("div", {className:"h-titulo"}, cancion(a.cancion_anio)), el("div", {className:"h-artista"}, a.cancion_anio.artista || ""),
      post("La más conocida de las que añadiste"),
      tops.length > 1 ? el("div", {className:"h-fila"}, ...tops.slice(1, 5).map(p => el("div", {className:"h-fila-c"},
        portada(p, "h-mini"), el("span", {}, p.titulo || p.t)))) : ""]},
    discos.length >= 2 && {g:3, m:discos[0].pista, fondo:"t:" + discos[0].pista, c: () => [pre("Tus discos del año"),
      el("div", {className:"h-discos"}, ...discos.slice(0, 6).map((d, k) => el("div", {className:"h-disco", style:`--k:${k}`},
        portada(d, "h-cuadro"), el("b", {}, d.nombre), el("span", {}, d.artista), el("small", {}, el("span", {}, num(d.n)), " ", el("span", {}, d.n === 1 ? "canción" : "canciones"))))),
      post("Los discos de los que más canciones añadiste")]},
    {g:4, m:mesTop && mesTop.cancion.id, fondo:fondoDe(mesTop && mesTop.cancion), c: () => {
      // el mes ganador en grande sobre su portada; debajo las 12 columnas (la ganadora con su cifra) y dos fichas iguales
      const max = Math.max(1, ...a.por_mes), [dd, mm] = a.dia.fecha.split("/").map(Number), cm = mesTop && mesTop.cancion;
      return [pre("Tu mes más fuerte"),
        el("div", {className:"h-mesgan"}, cm ? portada(cm, "h-mesgan-fondo") : "", el("i", {className:"h-mesgan-velo"}),
          el("div", {className:"h-mesgan-nombre"}, a.mes.nombre),
          el("div", {className:"h-mesgan-n"}, el("b", {}, num(a.mes.n)), " ", el("span", {}, "canciones añadidas")),
          cm ? el("div", {className:"h-mesgan-c"}, portada(cm, "h-mesgan-mini"),
            el("div", {}, el("small", {}, "La más conocida del mes"), el("b", {}, cancion(cm)), el("span", {}, cm.artista || ""))) : ""),
        el("div", {className:"h-meses"}, ...a.por_mes.map((n, i) => el("div", {className: i + 1 === nMes ? "h-mes top" : "h-mes"},
          el("b", {}, i + 1 === nMes ? fmt(n) : ""), el("div", {}, el("i", {style:`--h:${100 * n / max}%;--i:${i}`})), el("span", {}, M[i])))),
        el("div", {className:"h-par"},
          mesTop && mesTop.artista ? el("div", {className:"h-ficha"}, caraArtista({nombre:mesTop.artista}),
            el("div", {}, el("small", {}, "Artista del mes"), el("b", {}, mesTop.artista),
              mesTop.n_artista ? el("span", {}, num(mesTop.n_artista), " ", el("span", {}, mesTop.n_artista === 1 ? "canción" : "canciones")) : "")) : "",
          el("div", {className:"h-ficha"}, el("div", {className:"h-calendario"}, el("span", {}, M[(mm || 1) - 1]), el("b", {}, String(dd || ""))),
            el("div", {}, el("small", {}, "El día que más añadiste"), el("b", {}, a.dia.semana),
              el("span", {}, num(a.dia.n), " ", el("span", {}, a.dia.n === 1 ? "canción" : "canciones")))))];
    }},
    dec && {g:2, m:dec.pista, fondo:fondoDe(dec), c: () => {
      const max = Math.max(1, ...a.decadas.map(d => d.n));
      return [pre("Tu década favorita"), grande(dec.decada), cifra(dec.n, "canciones añadidas"),
        el("div", {className:"h-decadas", style:`--n:${a.decadas.length}`}, ...a.decadas.map((d, k) => el("div", {className: d === dec ? "h-dec top" : "h-dec"},
          el("div", {}, d.pista ? portada({pista:d.pista, titulo:d.decada}, "h-dec-portada") : "", el("i", {style:`--h:${100 * d.n / max}%;--i:${k}`})),
          el("b", {}, num(d.n)), el("span", {}, d.decada)))),
        a.edad_media != null ? cifra(a.edad_media, "años de media tenían tus canciones al añadirlas", 1) : ""];
    }},
    (a.antigua || a.reciente) && {g:3, m:(a.antigua || a.reciente).id, fondo:fondoDe(a.antigua, a.reciente), c: () => {
      // vertical: arriba la más antigua, abajo la más nueva y entre medias una regla con los años de distancia (en su fila: no pisa nada)
      const dif = a.antigua && a.reciente ? a.reciente.anio - a.antigua.anio : null;
      return [pre("Viaje en el tiempo"), el("div", {className:"h-viaje"},
        tiempo("La más antigua que añadiste", a.antigua),
        dif != null ? el("div", {className:"h-regla"}, el("i"),
          el("div", {className:"h-pildora"}, el("b", {}, num(dif)), " ", el("span", {}, dif === 1 ? "año de distancia" : "años de distancia"))) : "",
        tiempo("La más nueva que añadiste", a.reciente)),
        cifra(a.del_anio, "canciones recién salidas")];
    }},
    generos.length && {g:0, m:(tops[3] || tops[0] || {}).id, fondo:fondoDe(tops[2], tops[0]), c: () => [pre(a.generos_spotify.length ? "Tu género del año" : "Tu lista de género del año"), titular(generos[0].nombre),
      cifra(generos[0].n, "canciones añadidas"),
      el("div", {className:"h-burbujas"}, ...generos.slice(0, 7).map((g, k) => el("div", {className:"h-burbuja",
        style:`--s:${Math.round(64 + 116 * Math.sqrt(g.n / generos[0].n))};--h:${tono(g.nombre)};--k:${k}`}, el("span", {}, g.nombre), el("b", {}, num(g.n))))),
      a.n_nuevos_generos ? el("div", {className:"h-sub"}, el("span", {}, "Géneros nuevos para ti"), ": ", num(a.n_nuevos_generos)) : "",
      a.n_nuevos_generos ? chips(a.nuevos_generos) : ""]},
    a.nuevos_paises.length && {g:4, m:(a.artistas[1] || a.artistas[0] || {}).pista, fondo:a.artistas.length ? "a:" + a.artistas[0].nombre : null, c: () => {
      const caja = el("div", {className:"h-mapa"}), nuevos = new Set(a.nuevos_paises);
      const pintar = M => {
        const g = sv("svg", {viewBox:`-8 -8 ${M.w + 16} ${M.h + 16}`});
        for (const m of M.paises) {
          const n = nuevos.has(m.c);
          if (m.d) g.append(sv("path", {d:m.d, class: n ? "nuevo" : ""}));
          // un punto en cada país nuevo: los pequeños (Líbano, Estonia…) apenas se ven solo con el color
          const c = n && (m.p || centroPais(m.d));
          if (c) g.append(sv("circle", {cx:c[0], cy:c[1], r:20, class:"halo"}), sv("circle", {cx:c[0], cy:c[1], r:9, class:"nuevo punto"}));
        }
        caja.append(g);
      };
      MUNDO ? pintar(MUNDO) : api("/mundo.json").then(M => { MUNDO = M; pintar(M); }).catch(() => caja.remove());
      return [pre("Países nuevos en tus listas"), grande(num(a.nuevos_paises.length)), caja, chips(a.nuevos_paises.map(nombrePais))];
    }},
    perfil && {g:1, m:(tops[4] || {}).id || (a.artistas[2] || {}).pista, fondo:a.artistas.length ? "a:" + a.artistas[0].nombre : null, c: () => [pre("Tu perfil del año"),
      el("div", {className:"h-perfil-tarjeta"},
        el("div", {className:"h-icono"}, sv("svg", {viewBox:"0 0 100 100"}, ...(ICONOS[a.personalidad.tipo] || ICONOS.explorador)())),
        el("div", {className:"h-perfil"}, perfil[0]), post(perfil[1]), datoPerfil(),
        a.artistas.length ? el("div", {className:"h-caras"}, ...a.artistas.slice(0, 5).map(x => caraArtista(x))) : "")]},
    {g:5, m:a.cancion_anio.id, fondo:"t:" + a.cancion_anio.id, c: () => [el("div", {className:"h-poster"},
      el("div", {className:"h-poster-cab"}, el("img", {src: (document.querySelector(".logo img") || {}).src || "", alt:""}), el("b", {}, "Chronify"),
        el("span", {}, "Resumen del año"), el("span", {className:"h-poster-anio"}, String(y))),
      el("div", {className:"h-poster-tira"}, ...mosaico.slice(0, 5).map(p => portada(p, "h-cuadro"))),
      perfil ? el("div", {className:"h-poster-perfil"}, perfil[0]) : "",
      el("div", {className:"h-rejilla"}, ...[[num(a.n), "canciones añadidas"], [el("span", {}, num(Math.round(horas)), " h"), "de música nueva"],
        [num(a.n_nuevos_artistas), "artistas que descubriste"], [num(a.n_nuevos_generos), "géneros nuevos"]]
        .map(([v, k]) => el("div", {}, el("div", {className:"v"}, v), el("div", {className:"k"}, k)))),
      el("div", {className:"h-poster-cols"},
        el("div", {}, el("div", {className:"k"}, "Tus artistas"), el("ol", {}, ...a.artistas.slice(0, 3).map(x => el("li", {}, caraArtista(x, "h-cara peq"), el("span", {}, x.nombre))))),
        el("div", {}, el("div", {className:"k"}, "Tu canción del año"), el("div", {className:"v"}, cancion(a.cancion_anio)),
          el("div", {className:"k", style:"margin-top:10px"}, "Tu mes más fuerte"), el("div", {className:"v"}, a.mes.nombre),
          generos[0] ? el("div", {className:"k", style:"margin-top:10px"}, "Tu género del año") : "", generos[0] ? el("div", {className:"v"}, generos[0].nombre) : ""))),
      el("button", {className:"h-guardar", onclick: () => guardarCartel()}, "Guardar imagen")]},
  ].filter(Boolean);

  // el cartel como imagen (1080×1350) para compartirlo: dibujado en un canvas con las mismas cifras
  async function guardarCartel() {
    const W = 1080, H = 1350, cv = el("canvas", {width:W, height:H}), x = cv.getContext("2d");
    const cargar = url => new Promise(ok => { if (!url) return ok(null); const i = new Image(); i.crossOrigin = "anonymous";
      i.onload = () => ok(i); i.onerror = () => ok(null); i.src = url; });
    const tr = t => traducirTexto(t);  // el canvas no pasa por idioma.js
    const g = x.createLinearGradient(0, 0, W, H);
    g.addColorStop(0, "#1d0f33"); g.addColorStop(1, "#0b2c2a");
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    const fondo = await cargar(urlImagen("t:" + a.cancion_anio.id));
    if (fondo) { x.save(); x.filter = "blur(60px) brightness(.5) saturate(1.4)"; x.drawImage(fondo, -150, -150, W + 300, H + 300); x.restore(); }
    x.fillStyle = "#fff"; x.textBaseline = "alphabetic";
    const fuente = (p, w = 800) => { x.font = `${w} ${p}px system-ui, -apple-system, "Segoe UI", sans-serif`; };
    const corta = (t, max) => { t = String(t); while (x.measureText(t).width > max && t.length > 1) t = t.slice(0, -2) + "…"; return t; };
    fuente(34, 700); x.globalAlpha = .8; x.fillText(`Chronify · ${tr("Resumen del año")}`, 80, 110); x.globalAlpha = 1;
    fuente(150, 900); x.fillText(String(y), 74, 260);
    const ims = await Promise.all(mosaico.slice(0, 4).map(p => cargar(urlImagen("t:" + p.id))));
    ims.forEach((im, k) => {
      const X = 80 + k * 236, Y = 310, L = 212;
      x.save(); x.beginPath(); x.roundRect(X, Y, L, L, 22); x.clip();
      if (im) x.drawImage(im, X, Y, L, L); else { x.fillStyle = `hsl(${tono(mosaico[k].titulo || mosaico[k].t)} 60% 40%)`; x.fillRect(X, Y, L, L); }
      x.restore();
    });
    if (perfil) { fuente(64, 900); x.fillText(corta(tr(perfil[0]), W - 160), 80, 640); }
    [[fmt(a.n), "canciones añadidas"], [fmt(Math.round(horas)) + " h", "de música nueva"],
     [fmt(a.n_nuevos_artistas), "artistas que descubriste"], [fmt(a.n_nuevos_generos), "géneros nuevos"]].forEach(([v, k], j) => {
      const X = 80 + (j % 2) * 470, Y = 700 + Math.floor(j / 2) * 170;
      x.fillStyle = "rgba(255,255,255,.1)"; x.beginPath(); x.roundRect(X, Y, 450, 150, 24); x.fill();
      x.fillStyle = "#fff"; fuente(70, 900); x.fillText(v, X + 28, Y + 86); fuente(28, 600); x.globalAlpha = .8; x.fillText(corta(tr(k), 400), X + 28, Y + 126); x.globalAlpha = 1;
    });
    fuente(28, 700); x.globalAlpha = .7; x.fillText(tr("Tus artistas").toUpperCase(), 80, 1090); x.fillText(tr("Tu canción del año").toUpperCase(), 560, 1090); x.globalAlpha = 1;
    fuente(36, 800);
    a.artistas.slice(0, 3).forEach((t, k) => x.fillText(corta(`${k + 1}. ${t.nombre}`, 440), 80, 1145 + k * 52));
    x.fillText(corta(a.cancion_anio.titulo || a.cancion_anio.t, 440), 560, 1145);
    fuente(30, 500); x.globalAlpha = .8; x.fillText(corta(a.cancion_anio.artista || "", 440), 560, 1192); x.globalAlpha = 1;
    const blob = await new Promise(ok => cv.toBlob(ok, "image/png"));
    if (!blob) return toast("No se pudo crear la imagen");
    const nombre = `chronify-${y}.png`, f = new File([blob], nombre, {type:"image/png"});
    try {
      // en el móvil, el menú de compartir del sistema; en el PC se descarga
      if (TACTIL && navigator.canShare && navigator.canShare({files:[f]})) return await navigator.share({files:[f]});
    } catch (e) { if (e.name === "AbortError") return; }
    const u = URL.createObjectURL(blob);
    el("a", {href:u, download:nombre}).click();
    setTimeout(() => URL.revokeObjectURL(u), 5000);
    toast("Imagen guardada en Descargas");
  }

  const barras = el("div", {className:"h-barras"});
  const caja = el("div", {className:"historia"});
  caja.setAttribute("role", "dialog");
  caja.setAttribute("aria-modal", "true");
  const cerrarB = el("button", {className:"h-cerrar", title:"Cerrar", onclick: () => cerrar()}, "✕");
  let i = 0, pulsado = null, abierta = true;

  // música: un solo <audio> (se "desbloquea" aquí, dentro del toque que abre la historia) que cambia de canción
  const info = a.musica || {}, VOL = .45, CLAVE_SONIDO = "chronify_historia_sonido";
  const claveDe = id => id && info[id] && info[id][0] && info[id][1] ? info[id][0] + "|" + info[id][1] : "";
  let conSonido = localStorage.getItem(CLAVE_SONIDO) !== "0", suena = "", fundido = 0;
  const audio = new Audio();
  Object.assign(audio, {preload:"auto", crossOrigin:"anonymous", volume:0});
  for (const ev of ["playing", "pause"]) audio.addEventListener(ev, () => pintarSuena());  // las ondas, solo mientras suena
  const fundir = (hasta, ms, luego) => {
    cancelAnimationFrame(fundido);
    const v0 = audio.volume, t0 = performance.now();
    const paso = t => {
      const x = Math.min(1, Math.max(0, (t - t0) / ms));
      audio.volume = Math.min(1, Math.max(0, v0 + (hasta - v0) * x));
      if (x < 1) fundido = requestAnimationFrame(paso); else if (luego) luego();
    };
    fundido = requestAnimationFrame(paso);
  };
  let enFondo = false;
  const puedeSonar = () => abierta && conSonido && !pulsado && !document.hidden && !enFondo;
  const reanudar = () => { if (suena && audio.paused && puedeSonar()) audio.play().then(() => fundir(VOL, 600)).catch(() => {}); };
  // la canción de la pantalla actual; si no tiene (o aún no se sabe) sigue la que sonaba
  const sonar = () => {
    const id = D[i] && D[i].m, url = MUSICA.url[claveDe(id)] || "";
    if (!puedeSonar()) return;
    if (!url || url === suena) return reanudar();
    const poner = () => {
      if (!abierta) return;
      suena = url; suenaId = id; audio.loop = true; audio.src = url; audio.volume = 0;
      pintarSuena();
      audio.play().then(() => fundir(VOL, 900)).catch(() => {});
    };
    if (suena && !audio.paused) fundir(0, 350, poner); else poner();
  };
  const callar = (ms = 250) => fundir(0, ms, () => audio.pause());
  const sonidoB = el("button", {className:"h-sonido", onclick: () => {
    conSonido = !conSonido;
    localStorage.setItem(CLAVE_SONIDO, conSonido ? "1" : "0");
    pintarSonido();
    conSonido ? sonar() : callar();
  }});
  const pintarSonido = () => {
    sonidoB.textContent = conSonido ? "🔊" : "🔇"; sonidoB.title = traducirTexto(conSonido ? "Quitar el sonido" : "Poner el sonido");
    sonidoB.setAttribute("aria-label", sonidoB.title);
    pintarSuena();
  };
  // «está sonando» arriba a la izquierda, como en las historias de las redes: portada mini, «Canción · Artista» (se
  // desplaza si no cabe) y ondas mientras suena. Oculto si no suena nada; atenuado si está silenciado
  const suenaE = el("div", {className:"h-suena"});
  suenaE.dataset.sinTraducir = "";
  let suenaId = "";
  const marquesina = c => {
    const d = c.firstChild ? c.firstChild.scrollWidth - c.clientWidth : 0;
    c.classList.toggle("largo", d > 2);
    c.style.setProperty("--x", `${-d - 14}px`);
    c.style.setProperty("--t", `${Math.max(7, 4 + d / 20)}s`);
  };
  function pintarSuena() {
    const x = suenaId && info[suenaId];
    suenaE.hidden = !x || !suena;
    if (!x) return;
    suenaE.classList.toggle("mudo", !conSonido);
    suenaE.classList.toggle("parado", !conSonido || audio.paused);
    if (suenaE.dataset.id === suenaId) return;
    suenaE.dataset.id = suenaId;
    const t = el("div", {className:"h-suena-t"}, el("span", {}, [x[1], x[0]].filter(Boolean).join(" · ")));
    suenaE.replaceChildren(portada({id:suenaId, titulo:x[1]}, "h-suena-portada"), t,
      el("i", {className:"h-ondas"}, el("b"), el("b"), el("b"), el("b")));
    requestAnimationFrame(() => marquesina(t));
  }
  const medir = () => { const t = suenaE.querySelector(".h-suena-t"); if (t) marquesina(t); };
  addEventListener("resize", medir);
  const cab = el("div", {className:"h-cab"}, suenaE, sonidoB, cerrarB);
  pintarSonido();
  if (conSonido) { audio.src = SILENCIO; audio.play().catch(() => {}); }  // dentro del toque: luego ya puede sonar sola (sin loop: vacío)
  const segundoPlano = () => document.hidden || enFondo ? audio.pause() : reanudar();
  document.addEventListener("visibilitychange", segundoPlano);
  window.refrescarMusica = sonar;
  window.musicaEnFondo = si => { enFondo = si; segundoPlano(); };  // la app de Android al pasar a segundo plano
  const vistas = new Map(D.filter(d => claveDe(d.m)).map(d => [claveDe(d.m), info[d.m]]));  // en el orden de las pantallas
  pedirMusica([...vistas.values()]);
  const contar = raiz => {
    for (const e of raiz.querySelectorAll(".h-num")) {
      const n = Number(e.dataset.n), d = Number(e.dataset.d), t0 = performance.now(), dur = 1100;
      const f = e.dataset.anio ? String : fmt;
      if (QUIETO) { e.textContent = f(n); continue; }
      const paso = t => {
        const x = Math.min(1, Math.max(0, (t - t0) / dur)), v = n * (1 - (1 - x) ** 3);  // el primer fotograma puede ser anterior a t0
        e.textContent = f(x < 1 ? (d ? redondo(v, d) : Math.round(v)) : n);
        if (x < 1 && e.isConnected) requestAnimationFrame(paso);
      };
      requestAnimationFrame(paso);
    }
  };
  // llegan imágenes nuevas (pedirImagenes): se ponen en lo que ya está pintado
  window.refrescarFotos = () => caja.querySelectorAll(".h-foto:not(.con-img)").forEach(ponerFoto);
  const ir = n => {
    if (n < 0) n = 0;
    if (n >= D.length) return;  // en la tarjeta final se queda (para guardar la imagen): se cierra con ✕, Esc o atrás, como en UniSync
    i = n;
    barras.replaceChildren(...D.map((_, k) => el("div", {className: k < i ? "h-barra hecha" : k === i ? "h-barra on" : "h-barra"}, el("i"))));
    // la última se queda puesta (se cierra con ✕, Esc o atrás)
    if (i < D.length - 1) barras.children[i].firstChild.addEventListener("animationend", () => ir(i + 1), {once:true});
    const d = D[i], centro = el("div", {className:"h-centro"}, ...d.c());
    [...centro.children].forEach((c, k) => c.style.setProperty("--i", k));  // entrada escalonada
    const diapo = el("div", {className:`h-diapo h-g${d.g}`}, el("i", {className:"h-blob b1"}), el("i", {className:"h-blob b2"}), el("i", {className:"h-blob b3"}),
      d.fondo ? foto(d.fondo, "", "h-fondo") : "", d.capa ? d.capa() : "", el("i", {className:"h-velo"}), el("div", {className:"h-scroll"}, centro));
    caja.replaceChildren(barras, cab, diapo);
    contar(diapo);
    sonar();
    requestAnimationFrame(() => requestAnimationFrame(() => diapo.classList.add("lista")));  // arranca las barras de las gráficas
  };
  const tecla = e => {
    if (e.key === "Escape") cerrar();
    else if (e.key === "ArrowRight" || e.key === " ") { e.preventDefault(); ir(i + 1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); ir(i - 1); }
  };
  function cerrar() {
    removeEventListener("keydown", tecla); removeEventListener("resize", medir); caja.remove(); document.body.style.overflow = "";
    window.cerrarHistoria = null; window.refrescarFotos = null; window.refrescarMusica = null; window.musicaEnFondo = null;
    abierta = false;
    document.removeEventListener("visibilitychange", segundoPlano);
    fundir(0, 300, () => { audio.pause(); audio.removeAttribute("src"); audio.load(); });
  }
  window.cerrarHistoria = cerrar;  // el botón atrás del móvil la cierra (atrasApp)
  // mantener pulsado pausa; un toque corto pasa de pantalla (salvo en enlaces y botones)
  caja.addEventListener("pointerdown", e => {
    if (e.target.closest("a, button")) return;
    pulsado = {t: Date.now(), x: e.clientX};
    caja.classList.add("pausa");
    pulsado.h = setTimeout(() => { if (pulsado) callar(200); }, 250);  // mantener pulsado: también la música
  });
  const soltar = e => {
    if (!pulsado) return;
    caja.classList.remove("pausa");
    const corto = Date.now() - pulsado.t < 250, x = pulsado.x;
    clearTimeout(pulsado.h);
    pulsado = null;
    if (corto && e.type === "pointerup") ir(x < innerWidth / 3 ? i - 1 : i + 1);
    else reanudar();
  };
  caja.addEventListener("pointerup", soltar);
  caja.addEventListener("pointercancel", soltar);
  caja.addEventListener("contextmenu", e => e.preventDefault());  // mantener pulsado en el móvil no abre menús
  addEventListener("keydown", tecla);
  document.activeElement?.blur();  // que el espacio no vuelva a pulsar el botón que lo abrió
  document.body.style.overflow = "hidden";
  document.body.append(caja);
  ir(0);
}

// fotos mensuales de Mix (o de la lista principal): cómo cambia la colección (aparece a partir del segundo mes)
function evolucionTabla(fotos) {
  if (fotos.length < 2) return el("div", {className:"muted small", style:"margin-top:14px"},
    "Evolución mes a mes: cada mes se guarda una foto de tus cifras; a partir del mes que viene verás aquí cómo cambian.");
  const dif = (a, b) => { const d = a - b; return d ? ` (${d > 0 ? "+" : ""}${fmt(Math.round(d * 10) / 10)})` : ""; };
  return el("div", {style:"margin-top:14px"}, el("div", {className:"sub"}, "Evolución mes a mes"),
    el("table", {}, el("thead", {}, el("tr", {}, ...["Mes", "Canciones", "Artistas", "Horas", "Países", "Año mediano"].map(h => el("th", {}, h)))),
      el("tbody", {}, ...fotos.map((f, i) => { const p = fotos[i - 1] || f; return el("tr", {},
        el("td", {}, f.fecha.slice(0, 7)), el("td", {}, fmt(f.canciones) + dif(f.canciones, p.canciones)),
        el("td", {}, fmt(f.artistas) + dif(f.artistas, p.artistas)), el("td", {}, fmt(f.horas) + dif(f.horas, p.horas)),
        el("td", {}, fmt(f.paises) + dif(f.paises, p.paises)), el("td", {}, String(f.anio_mediana))); }))));
}

// tras corregir países: se recalcula todo (mapa, rankings…) al poco de la última corrección, sin perder la posición
let REFRESCO_STATS = null;
function refrescarStatsLuego() {
  clearTimeout(REFRESCO_STATS);
  REFRESCO_STATS = setTimeout(async () => {
    if (!$("#stats").classList.contains("on")) return;  // al volver a la pestaña ya se recalcula
    const y = scrollY;
    await cargarStats(true);
    scrollTo(0, y);
  }, 1500);
}

// sin desplazamiento propio (en el móvil atrapaba el dedo): las primeras y «Ver todos (N)» despliega el resto
function sinPais(lista, cuantas = 8) {
  const fila_ = a => {
    const inp = el("input", {size:3, maxLength:2, placeholder:"ES", style:"width:46px;padding:3px 6px"});
    const guardar = async () => {
      try { await api("/api/artista", {nombre:a.nombre, pais:inp.value}); toast(`${a.nombre}: ${inp.value.toUpperCase()}`); fila.style.opacity = .4; refrescarStatsLuego(); }
      catch (e) { toast(e.message); } };
    inp.onkeydown = e => { if (e.key === "Enter") guardar(); };
    const fila = el("div", {className:"row", style:"gap:6px;margin:3px 0;font-size:13px"}, inp, el("button", {className:"mini", onclick:guardar}, "ok"),
      el("span", {}, a.nombre), el("span", {className:"muted small"}, `${a.n} canc.${a.buscado ? "" : " · sin buscar aún"}`));
    return fila;
  };
  const caja = el("div", {}, ...lista.slice(0, cuantas).map(fila_));
  if (lista.length > cuantas) {
    const todos = el("a", {href:"#", className:"small", style:"display:inline-block;margin-top:6px"}, `Ver todos (${fmt(lista.length)})`);
    todos.onclick = e => { e.preventDefault(); todos.replaceWith(...lista.slice(cuantas).map(fila_)); };
    caja.append(todos);
  }
  return caja;
}

async function vigilarArtistas() {
  let a;
  try { a = await api("/api/artistas"); } catch (e) { return; }
  $("#stArt").replaceChildren(a.activo
    ? el("span", {}, el("span", {className:"tag info"}, `Buscando países en MusicBrainz ${a.hechos}/${a.total}`),
        el("span", {className:"muted"}, ` ~${Math.ceil((a.total - a.hechos) * 1.1 / 60)} min · ${a.actual} `),
        el("button", {className:"mini", onclick: () => api("/api/artistas", {cancelar:true})}, "parar"))
    : a.pendientes ? el("span", {}, el("span", {className:"muted"}, `${fmt(a.pendientes)} artistas sin buscar país `),
        el("button", {className:"mini pri", onclick: async () => { try { await api("/api/artistas", {}); vigilarArtistas(); } catch (e) { toast(e.message); } }},
          `Buscar en MusicBrainz (~${Math.ceil(a.pendientes * 1.1 / 60)} min)`))
    : el("span", {className:"muted"}, "Países de todos los artistas buscados en MusicBrainz"),
    a.error ? el("span", {className:"error"}, " Error: " + a.error) : "");
  if (a.activo) { ART_ACTIVO = true; setTimeout(vigilarArtistas, 3000); }
  else if (ART_ACTIVO) { ART_ACTIVO = false; if ($("#stats").classList.contains("on")) cargarStats(); }
}
let ART_ACTIVO = false;

// Discos: canciones que tienes de cada disco; total de canciones y duración del disco entero, de MusicBrainz
function tarjetasDiscos(d) {
  const r = d.resumen, sinDatos = !r.con_total;
  const heroe = (v, k) => el("div", {className:"hero"}, el("div", {className:"v"}, v), el("div", {className:"k"}, k));
  const disco = x => enlaceSpotify("search", `${x.artista === "Varios artistas" ? "" : x.artista + " "}${x.disco}`, x.disco);
  const li = (x, extra) => el("li", {}, disco(x), el("span", {className:"muted"}, ` · ${x.artista} · ${x.anio || "?"} · ${extra(x)}`));
  const lista = (xs, extra, vacio = "Sin datos todavía") => xs.length ? el("ul", {className:"lista-mini"}, ...xs.map(x => li(x, extra)))
    : el("div", {className:"muted small"}, vacio);
  const aviso = "Pulsa «Buscar discos en MusicBrainz» arriba para saber cuántas canciones tiene cada disco y cuánto dura.";
  const minutos = ms => `${Math.round(ms / 60000)} min`;
  const tips = x => [el("b", {}, `${x.artista} - ${x.disco}`), el("div", {className:"muted"}, x.titulos.join(" · ") + (x.n > x.titulos.length ? " …" : ""))];
  const out = [];
  out.push(ancho(tarjeta("Tus discos", `Canciones de la lista agrupadas por disco y artista (los singles y EP, aparte). El total de canciones y la duración de cada disco salen de MusicBrainz: ${fmt(r.con_total)} de ${fmt(r.discos)} discos con dato.`,
    el("div", {className:"heroes cuatro"},
      heroe(fmt(r.discos), "discos distintos"), heroe(r.media != null ? fmt(r.media) : "–", "canciones por disco de media"),
      heroe(fmt(r.completos), "discos completos"), heroe(r.edad_media != null ? `${r.edad_media} años` : "–", "edad media de tus discos")),
    sinDatos ? el("div", {className:"muted small"}, aviso) : "")));
  out.push(tarjeta("Discos de los que más canciones tienes", "Sin contar singles ni EP",
    hbar(d.mas_canciones.map(x => ({nombre:x.disco, n:x.n, total:x.total, extra:x.artista, tip:tips(x)})),
      {valor: x => x.total ? `${x.n}/${x.total}` : fmt(x.n)})));
  out.push(tarjeta("Cuánto te falta para completar cada disco", "Discos que tienes a medias, los más cerca de estar completos primero: 6/8 = tienes 6 de sus 8 canciones (discos de 5 canciones o más con dato de MusicBrainz, de los que tienes al menos 2)",
    d.mas_completos.length ? hbar(d.mas_completos.map(x => ({nombre:x.disco, n:x.pct, extra:x.artista, tienes:x.n, total:x.total,
      tip:[...tips(x), el("div", {}, x.total - x.n === 1 ? "Te falta 1 canción" : `Te faltan ${x.total - x.n} canciones`)]})),
      {color:"var(--s1)", max:100, valor: x => `${x.n} % · ${x.tienes}/${x.total}`})
      : el("div", {className:"muted small"}, sinDatos ? aviso : "Ninguno a medias"),
    el("div", {className:"sub", style:"margin-top:14px"}, `Discos completos (${fmt(r.completos)})`),
    lista(d.completos, x => `${x.total} canciones`, sinDatos ? "Sin datos todavía" : "Ninguno todavía")));
  out.push(tarjeta("Los discos más largos y más cortos", "Duración del disco entero (álbumes según MusicBrainz: sin singles, EP ni recopilatorios de varios artistas)",
    el("div", {className:"cols2"},
      el("div", {}, el("div", {className:"sub"}, "Los más largos"), lista(d.largos, x => minutos(x.ms))),
      el("div", {}, el("div", {className:"sub"}, "Los más cortos"), lista(d.cortos, x => minutos(x.ms))))));
  out.push(tarjeta("Discos con más y menos canciones", "Canciones del disco entero (álbumes según MusicBrainz)",
    el("div", {className:"cols2"},
      el("div", {}, el("div", {className:"sub"}, "Con más canciones"), lista(d.mas_pistas, x => `${x.total} canciones`)),
      el("div", {}, el("div", {className:"sub"}, "Con menos canciones"), lista(d.menos_pistas, x => `${x.total} canciones`)))));
  out.push(tarjeta("Tus discos por década", "Discos distintos según el año en que salió el disco",
    barrasV(d.por_decada.map(x => ({x:x.decada.slice(2), n:x.n, tip:[el("b", {}, x.decada), `${fmt(x.n)} discos`]})), {alto:190, W:440})));
  out.push(tarjeta("Artistas con más discos", "De cuántos discos distintos tienes canciones",
    d.artistas.length ? hbar(d.artistas.map(a => ({nombre:a.nombre, n:a.n, tip:[el("b", {}, a.nombre), el("div", {className:"muted"}, a.discos.join(" · "))]})), {color:"var(--s2)"})
      : el("div", {className:"muted small"}, "Ningún artista con más de un disco")));
  const cur = d.curiosidades.slice(0, Math.floor(d.curiosidades.length / 4) * 4);
  if (cur.length) out.push(ancho(tarjeta("Curiosidades de tus discos", "",
    el("div", {className:"curios"}, ...cur.map(c => el("div", {className:"curio"}, el("div", {className:"k"}, c.t),
      el("div", {className:"v"}, c.buscar ? enlaceSpotify("search", c.buscar, c.v) : c.v), c.d ? el("div", {className:"d"}, c.d) : ""))))));
  return out;
}

async function vigilarDiscos() {
  clearTimeout(DISC_TIMER);  // una sola consulta en marcha aunque se llame otra vez al recalcular la página
  const lista = $("#stLista").value || "";
  let a;
  try { a = await api("/api/discos?lista=" + encodeURIComponent(lista)); } catch (e) { return; }
  const min = n => Math.max(1, Math.ceil(n * 2.2 / 60));  // 2 peticiones por disco, 1 por segundo
  $("#stDisc").replaceChildren(a.activo
    ? el("span", {}, el("span", {className:"tag info"}, `Buscando discos en MusicBrainz ${a.hechos}/${a.total}`),
        el("span", {className:"muted"}, ` ~${min(a.total - a.hechos)} min · ${a.actual} `),
        el("button", {className:"mini", onclick: () => api("/api/discos", {cancelar:true})}, "parar"))
    : a.pendientes ? el("span", {}, el("span", {className:"muted"}, `${fmt(a.pendientes)} discos sin buscar `),
        el("button", {className:"mini pri", onclick: async () => { try { await api("/api/discos", {lista}); vigilarDiscos(); } catch (e) { toast(e.message); } }},
          `Buscar discos en MusicBrainz (~${min(a.pendientes)} min)`))
    : el("span", {className:"muted"}, "Discos buscados en MusicBrainz"),
    a.error ? el("span", {className:"error"}, " Error: " + a.error) : "");
  if (a.activo) { DISC_ACTIVO = true; DISC_VUELTAS = (DISC_VUELTAS + 1) % 10; DISC_TIMER = setTimeout(vigilarDiscos, 3000);
    // cada ~30 s se recalcula la página con lo que ya se ha encontrado (sin perder la posición)
    if (!DISC_VUELTAS) refrescarStatsLuego(); }
  else if (DISC_ACTIVO) { DISC_ACTIVO = false; refrescarStatsLuego(); }
}
let DISC_ACTIVO = false, DISC_VUELTAS = 0, DISC_TIMER = null;

// botón atrás del móvil (MainActivity): primero cierra el resumen del año si está abierto; true = ya hecho
function atrasApp() {
  if (window.cerrarHistoria) { window.cerrarHistoria(); return true; }
  return false;
}
