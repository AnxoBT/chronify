// Estadísticas: «Tus escuchas» (historial de Spotify, core/escuchas.py). Solo aparece si se ha importado el historial
// (Importar zip… con el paquete de «Descargar tus datos» de Spotify o, en el PC, dejándolo en Descargas).
let ESC_ANIO = "", ESC_POR = "n", ESC = null;  // año elegido ("" = siempre) y orden de los rankings (n | min)

async function cargarEscuchas() {
  const caja = $("#stEscuchas");
  if (!caja) return;
  try { ESC = await api("/api/escuchas" + (ESC_ANIO ? "?anio=" + ESC_ANIO : "")); }
  catch (e) { caja.replaceChildren(); return; }
  if (!ESC.hay) { caja.replaceChildren(); return; }
  if (ESC_ANIO && ESC.anio == null) ESC_ANIO = "";
  pintarEscuchas();
}

const horasTxt = h => (h >= 10 ? fmt(Math.round(h)) : (h || 0).toLocaleString(LOCALE, {maximumFractionDigits:1})) + " h";
const minTxt = m => m >= 120 ? horasTxt(m / 60) : `${fmt(m)} min`;
const vecesTxt = n => n === 1 ? "1 vez" : `${fmt(n)} veces`;
const NOMBRE_PLATAFORMA = {movil:"Móvil", pc:"PC", web:"Navegador", otro:"Altavoces, TV y otros"};
const SEGMENTO = {"super listeners":"Superfán", "moderate listeners":"Oyente habitual", "light listeners":"Oyente ocasional",
  "recently active listeners":"Lo escuchas desde hace poco", "previously active listeners":"Lo escuchabas antes", "lapsed listeners":"Lo has dejado"};

// canción con enlace (por id; si es del historial de un año, sin id, búsqueda en Spotify) y detalles en gris
function cancionEsc(c, ...detalles) {
  const ds = detalles.filter(Boolean);
  return el("li", {}, c.id ? enlaceSpotify("track", c.id, c.t) : enlaceSpotify("search", c.buscar || c.t, c.t),
    ...ds.flatMap(d => [el("span", {className:"muted"}, " · "), el("span", {className:"muted"}, d)]));
}

function pintarEscuchas() {
  const s = ESC, r = s.resumen || {}, caja = $("#stEscuchas");
  const heroe = (v, k) => el("div", {className:"hero"}, el("div", {className:"v"}, v), el("div", {className:"k"}, k));
  const boton = (txt, on, fn) => el("button", {className: on ? "pri mini" : "mini", onclick: fn}, txt);
  const periodo = el("div", {className:"row", style:"margin:4px 0 0"},
    boton("Siempre", !ESC_ANIO, () => { ESC_ANIO = ""; cargarEscuchas(); }),
    ...s.anios.map(y => boton(String(y), ESC_ANIO === String(y), () => { ESC_ANIO = String(y); cargarEscuchas(); })),
    s.anios.length ? el("span", {style:"margin-left:auto", className:"row"},
      boton("Por reproducciones", ESC_POR === "n", () => { ESC_POR = "n"; pintarEscuchas(); }),
      boton("Por tiempo", ESC_POR === "min", () => { ESC_POR = "min"; pintarEscuchas(); })) : "");
  const cab = el("div", {className:"box"}, el("h3", {style:"margin:0 0 4px"}, "Tus escuchas"),
    el("div", {className:"muted small"}, s.anios.length
      ? `Historial de Spotify del ${s.desde} al ${s.hasta}${s.reducido ? " (historial de un año: sin saltos ni plataformas)" : ""}. Cuenta como reproducción a partir de 30 segundos; los podcasts van aparte.`
      : "Datos de tu cuenta de Spotify (sin historial de escuchas todavía)."),
    periodo);
  const out = [cab];
  if (s.anios.length) {
    out.push(el("div", {className:"heroes"},
      heroe(horasTxt(r.horas), `de música (${fmt(Math.round(r.horas / 24))} días)`), heroe(fmt(r.reproducciones), "reproducciones"),
      heroe(fmt(r.canciones), "canciones distintas"), heroe(fmt(r.artistas), "artistas"),
      heroe(fmt(r.dias), "días escuchando"), heroe(`${fmt(r.min_dia)} min`, "al día (los días que escuchas)"),
      heroe(r.pct_saltadas != null ? `${r.pct_saltadas} %` : "–", "canciones saltadas"),
      r.horas_podcast || r.horas_audiolibro ? heroe(horasTxt(r.horas_podcast + r.horas_audiolibro), "de podcasts y audiolibros")
        : heroe(fmt(r.nuevos_artistas), "artistas nuevos")));
  }
  const grid = el("div", {className:"st-grid"}), C = [];
  if (s.anios.length) {
    // cuánto escuchas
    const M = IDIOMA === "en" ? ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
      : ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
    const fmtY = v => fmt(v);
    if (s.por_anio) {
      const cada = MOVIL() ? (s.meses.length > 36 ? 12 : 6) : s.meses.length > 36 ? 6 : 3;
      C.push(ancho(tarjeta("Cuánto escuchas", "Horas de música cada año y cada mes",
        el("div", {className:"cols2"},
          el("div", {}, el("div", {className:"sub"}, "Por año"),
            barrasV(s.por_anio.map(d => ({x:String(d.anio), n:Math.round(d.horas), tip:[el("b", {}, String(d.anio)), horasTxt(d.horas)]})), {alto:170, W:440, formatoY:fmtY})),
          el("div", {}, el("div", {className:"sub"}, "Mes a mes"),
            barrasV(s.meses.map((m, i) => ({x: i % cada === 0 ? m.mes.slice(2).replace("-", "/") : "", n:Math.round(m.horas),
              tip:[el("b", {}, m.mes), horasTxt(m.horas)]})), {alto:170, W:440, formatoY:fmtY}))))));
    } else {
      C.push(ancho(tarjeta("Cuánto escuchas", `Horas de música cada mes de ${s.anio}`,
        barrasV(s.por_mes.map((h, i) => ({x:M[i], n:Math.round(h), tip:[el("b", {}, `${M[i]} ${s.anio}`), horasTxt(h)]})), {alto:170, formatoY:fmtY}))));
    }
    // cuándo
    const D = IDIOMA === "en" ? ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] : ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"];
    const maxSem = s.semana.indexOf(Math.max(...s.semana)), maxHora = s.horas_dia.indexOf(Math.max(...s.horas_dia));
    C.push(ancho(tarjeta("Cuándo escuchas", `Día de la semana y hora (la de este dispositivo). Tu día: ${D[maxSem]} · tu hora: ${maxHora}:00`,
      calor(D.map((d, i) => ({nombre:d, valores:s.calor[i]})), [...Array(24).keys()].map(h => h % 3 === 0 ? String(h) : ""),
        {tip:(f, h, v) => [el("b", {}, `${f.nombre} de ${h}:00 a ${h}:59`), minTxt(v)]}))));
    // rankings
    const porT = ESC_POR === "min";
    const canc = porT ? s.canciones_tiempo : s.canciones, arts = porT ? s.artistas_tiempo : s.artistas;
    C.push(tarjeta("Canciones que más escuchas", porT ? "Por tiempo escuchado" : "Por reproducciones (30 s o más)",
      el("ol", {className:"lista-mini"}, ...canc.map(c => cancionEsc(c, vecesTxt(c.n), minTxt(c.min))))));
    C.push(tarjeta("Artistas que más escuchas", porT ? "Por tiempo escuchado" : "Por reproducciones (30 s o más)",
      hbar(arts.map(a => ({nombre:a.nombre, n: porT ? a.min : a.n, extra: a.desde ? `desde ${a.desde}` : "",
        tip:[el("b", {}, a.nombre), `${vecesTxt(a.n)} · ${minTxt(a.min)}`]})), {valor: d => porT ? minTxt(d.n) : fmt(d.n)})));
    if (s.discos.length) C.push(tarjeta("Discos que más escuchas", "Por reproducciones de sus canciones",
      hbar(s.discos.map(d => ({nombre:d.nombre, n:d.n, extra:d.artista, tip:[el("b", {}, `${d.artista} - ${d.nombre}`), `${vecesTxt(d.n)} · ${minTxt(d.min)}`]})), {color:"var(--s1)"})));
    const desc = s.descubrimientos;
    C.push(tarjeta("Descubrimientos", s.anio ? `Artistas que escuchaste por primera vez en ${s.anio}: ${fmt(r.nuevos_artistas)}` : "Artistas nuevos cada año (primera vez que suenan en tu historial)",
      s.anio ? "" : barrasV(desc.por_anio.map(d => ({x:String(d.anio), n:d.n, tip:[el("b", {}, String(d.anio)), `${fmt(d.n)} artistas nuevos`]})), {alto:140, W:440}),
      el("div", {className:"sub", style:"margin-top:10px"}, s.anio ? "Los que más te engancharon" : "Los primeros de tu historial"),
      (s.anio ? desc.nuevos : desc.primeros).length ? "" : el("div", {className:"muted small"}, "Ningún artista nuevo este año."),
      el("ul", {className:"lista-mini"}, ...(s.anio ? desc.nuevos : desc.primeros).map(a => el("li", {}, el("b", {}, a.nombre),
        el("span", {className:"muted"}, " · "), el("span", {className:"muted"}, a.desde),
        a.n ? el("span", {className:"muted"}, " · ") : "", a.n ? el("span", {className:"muted"}, vecesTxt(a.n)) : "")))));
    if (s.saltos) C.push(tarjeta("Las que más saltas", `Saltas el ${r.pct_saltadas} % de las canciones · ${r.pct_aleatorio} % en aleatorio · ${r.pct_sin_conexion} % sin conexión`,
      s.saltos.length ? el("ol", {className:"lista-mini"}, ...s.saltos.map(c => cancionEsc(c, `${fmt(c.saltos)} saltos`, `${c.pct} %`)))
        : el("div", {className:"muted"}, "Casi nunca saltas canciones.")));
    if (s.plataformas) C.push(tarjeta("Dónde escuchas", "Horas de música por tipo de dispositivo y país de conexión",
      hbar(s.plataformas.map(p => ({nombre:NOMBRE_PLATAFORMA[p.nombre] || p.nombre, n:p.horas})), {valor: d => horasTxt(d.n)}),
      s.paises.length > 1 ? el("div", {className:"sub", style:"margin-top:12px"}, "Países") : "",
      s.paises.length > 1 ? hbar(s.paises.map(p => ({nombre:nombrePais(p.codigo), n:p.horas})), {color:"var(--s2)", valor: d => horasTxt(d.n)}) : ""));
  }
  // cruce con tus listas (y la biblioteca)
  const x = s.cruce;
  if (x && x.total) {
    C.push(ancho(tarjeta("Tus escuchas y tus listas", `Lo que escuchas y no tienes guardado, y lo que tienes y no escuchas (${fmt(x.total)} canciones en tus listas y tu biblioteca)`,
      el("div", {className:"cols2"},
        el("div", {}, el("div", {className:"sub"}, `Escuchas mucho y no está en ninguna lista (${fmt(x.n_fuera)})`),
          x.fuera.length ? el("ol", {className:"lista-mini"}, ...x.fuera.map(c => cancionEsc(c, vecesTxt(c.n))))
            : el("div", {className:"muted small"}, "Todo lo que escuchas a menudo ya está en tus listas.")),
        el("div", {}, el("div", {className:"sub"}, `Nunca suenan (${fmt(x.nunca.n)}) · casi nunca, 1 o 2 veces (${fmt(x.poco.n)})`),
          x.nunca.muestra.length ? el("ul", {className:"lista-mini"}, ...x.nunca.muestra.map(c => el("li", {}, enlaceSpotify("track", c.id, c.t))))
            : el("div", {className:"muted small"}, "Escuchas todas las canciones de tus listas."),
          x.poco.muestra.length ? el("div", {className:"sub", style:"margin-top:10px"}, "Casi nunca") : "",
          x.poco.muestra.length ? el("ul", {className:"lista-mini"}, ...x.poco.muestra.slice(0, 5).map(c => el("li", {}, enlaceSpotify("track", c.id, c.t)))) : "")))));
  }
  // del paquete «Datos de la cuenta»
  const cu = s.cuenta || {};
  if (cu.biblioteca) {
    const b = cu.biblioteca;
    C.push(tarjeta("Tu biblioteca de Spotify", `${fmt(b.canciones)} canciones guardadas · ${fmt(b.discos)} discos · ${fmt(b.artistas)} artistas que sigues`,
      b.pct_escuchadas != null ? el("div", {}, `Has escuchado alguna vez el ${b.pct_escuchadas} % de tus canciones guardadas.`) : "",
      b.artistas_mas.length ? el("div", {className:"sub", style:"margin-top:10px"}, "Los artistas que sigues que más escuchas") : "",
      b.artistas_mas.length ? hbar(b.artistas_mas.map(a => ({nombre:a.nombre, n:a.n}))) : "",
      b.artistas_sin_escuchar && b.artistas_sin_escuchar.n ? el("div", {className:"sub", style:"margin-top:10px"}, `Sigues y no escuchas (${fmt(b.artistas_sin_escuchar.n)})`) : "",
      b.artistas_sin_escuchar && b.artistas_sin_escuchar.n ? el("div", {className:"small"}, b.artistas_sin_escuchar.muestra.join(", ")) : ""));
  }
  if (cu.marquee) C.push(tarjeta("Cómo te ve Spotify", "Lo que Spotify dice de ti con cada artista (Marquee, de los datos de tu cuenta)",
    ...cu.marquee.flatMap(g => [el("div", {className:"sub", style:"margin-top:8px"}, `${SEGMENTO[g.segmento.toLowerCase()] || g.segmento} (${fmt(g.n)})`),
      el("div", {className:"small"}, g.artistas.join(", ") + (g.n > g.artistas.length ? "…" : ""))])));
  if (cu.busquedas) C.push(tarjeta("Lo que más buscas", `Búsquedas en Spotify (${fmt(cu.busquedas.n)} distintas; solo se guarda el texto)`,
    hbar(cu.busquedas.top.map(q => ({nombre:q.q, n:q.n})), {color:"var(--s2)"})));
  if (s.podcasts) C.push(tarjeta("Podcasts", `${horasTxt(r.horas_podcast)} de podcasts (no cuentan en lo demás)`,
    hbar(s.podcasts.map(p => ({nombre:p.nombre, n:p.horas})), {color:"var(--s3)", valor: d => horasTxt(d.n)})));
  // récords
  if (s.anios.length) {
    const curio = (k, v, d) => el("div", {className:"curio"}, el("div", {className:"k"}, k), el("div", {className:"v"}, v), d ? el("div", {className:"d"}, d) : "");
    const rep = (s.repetidas_dia || [])[0], pc = s.primera_cancion;
    const enlace = c => c.id ? enlaceSpotify("track", c.id, c.t) : enlaceSpotify("search", c.buscar || c.t, c.t);
    C.push(ancho(tarjeta("Récords", "",
      el("div", {className:"curios"},
        curio("Racha más larga", s.racha ? `${fmt(s.racha.dias)} días` : "–", s.racha ? `${s.racha.desde} – ${s.racha.hasta}` : ""),
        curio("El día que más escuchaste", s.dia_record ? horasTxt(s.dia_record.horas) : "–", s.dia_record ? s.dia_record.fecha : ""),
        curio("Lo más repetido en un día", rep ? enlace(rep) : "–", rep ? `${vecesTxt(rep.n)} el ${rep.fecha}` : ""),
        curio(s.anio ? "Tu primera canción del año" : "La primera de tu historial", pc ? enlace(pc) : "–", pc ? pc.fecha : "")))));
  }
  // por parejas: una tarjeta de media anchura sola en su fila ocupa la fila entera (sin huecos)
  let suelta = 0;
  C.forEach((t, i) => {
    if (t.classList.contains("ancho")) return;
    if (suelta) { suelta = 0; return; }
    const sig = C[i + 1];
    if (!sig || sig.classList.contains("ancho")) ancho(t); else suelta = 1;
  });
  grid.append(...C);
  out.push(grid);
  caja.replaceChildren(...out);
}
