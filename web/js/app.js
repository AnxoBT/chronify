// Ordenar (tus listas, lo que no cuadra, ordenar y fechas por revisar), Spotify, Ajustes (sincronizar, tus listas,
// copia, historial, avanzado, acerca de) y la guía de inicio
let E = null;
async function cargar(recargar) {
  $("#hstat").textContent = "Leyendo…";
  try { E = await api("/api/estado" + (recargar ? "?recargar=1" : "")); }
  catch (e) { $("#hstat").textContent = "Error: " + e.message; toast("Error al leer: " + e.message); return; }
  if (recargar) {
    const zips = [...new Set(E.listas.map(l => l.origen.split(":")[0]))];
    toast(E.listas.length ? `Leídas ${E.listas.length} listas de ${zips.join(", ")}` : "No he encontrado ningún zip/CSV de Exportify en " + E.carpetas.join(" ; "));
  }
  const nErr = E.avisos.filter(a => a.gravedad === "error").length;
  $("#hstat").textContent = `${E.fuente} · ${E.cargado}`;
  $("#cards").replaceChildren(
    card("Listas", E.listas.length), card("Canciones", E.fechas.total),
    card("Fechas por revisar", E.fechas.aprox), card("Errores", nErr, nErr ? "error" : "ok"),
    card("Listas a reordenar", E.orden.filter(o => !o.fija && !o.ordenada).length));
  $("#tlistas").replaceChildren(...E.listas.map(l => el("tr", {}, el("td", {}, nombreLista(l.nombre)), el("td", {}, l.pistas),
    el("td", {className:"muted small"}, l.origen), el("td", {className:"muted small"}, l.fecha))));
  $("#carpetas").textContent = "Busca en: " + E.carpetas.join(" ; ");
  // sin listas: un solo paso claro (importar); con listas, leer de nuevo pasa a ser secundario
  const hay = E.listas.length > 0;
  $("#sinListas").style.display = hay ? "none" : "";
  $("#sinListas").replaceChildren(hay ? "" : vacio("Todavía no hay listas. Exporta las tuyas con Exportify (Export All) e impórtalas aquí.",
    "Importar zip…", () => $("#importarArchivo").click()));
  $("#cards").style.display = $("#conListas").style.display = hay ? "" : "none";
  $("#recargar").className = $("#importar").className = "";  // la acción principal es la del estado vacío
  if (E.android) modoAndroid();
  if (E.web) modoWeb();
  pintarAvisos(); pintarOrden(); pintarPendiente(E.pendiente, E.cupo);
}

// Versión web (iPhone, Mac, cualquier navegador): sin carpetas, sin actualizador ni USB; los datos viven en el navegador
function modoWeb() {
  if (document.body.classList.contains("web")) return;
  document.body.classList.add("web");
  $("#recargar").style.display = "none";
  $("#carpetas").style.display = "none";
  $("#avanzadoBox").style.display = "none";  // ni carpetas ni actualizador
  $("#verBuscar").style.display = "none";
  $("#guardarTxt").closest(".box").style.display = "none";  // cada txt se descarga o se copia desde su lista
  $("#copiaAhora").textContent = "Descargar copia";
  $("#copiaAyuda").textContent = "Tus datos se guardan en este navegador: descarga una copia de vez en cuando (si borras " +
    "los datos del navegador o cambias de dispositivo, la restauras). También sirve una copia del PC. Tiene datos privados: " +
    "no la subas a ningún sitio público.";
  pintarModoSinc();
}

// En el móvil la app no puede leer la carpeta Descargas: el zip se elige con "Importar zip"
function modoAndroid() {
  document.body.classList.add("android");
  $("#recargar").style.display = "none";
  $("#carpetas").style.display = "none";
  $("#expBox").style.display = "none";
  // la app de Spotify del móvil no deja seleccionar todo y pegar: los txt no sirven, se ordena por la API
  $("#guardarTxt").closest(".box").style.display = "none";
  $("#copiaBox").style.display = "none";  // la copia se hace en el PC (aquí se puede restaurar desde Sincronizar)
  pintarModoSinc();
}

// Aviso arriba si un orden en Spotify se quedó a medias (cupo diario, bloqueo o cancelado)
function pintarPendiente(p, c) {
  const box = $("#pend");
  if (!p || !p.listas || !p.listas.length || SP_ACTIVO) { box.style.display = "none"; return; }
  box.style.display = "block";
  const libres = c && !E.bloqueado ? c.libres : 0;
  box.replaceChildren(el("div", {className:"row"},
    el("b", {}, `Ordenar en Spotify quedó a medias (${p.t}): ${p.listas.join(", ")}`),
    libres ? el("button", {className:"pri", onclick: spTarea("/api/spotify/seguir")}, `Seguir ahora (quedan ${libres} cambios hoy)`)
           : el("span", {className:"tag aviso"}, E.bloqueado ? `Spotify bloqueado hasta ${E.bloqueado}` : `Cupo de hoy gastado: se libera a partir de ${horaCupo(c)}`)),
    el("div", {className:"muted small", style:"margin-top:6px"},
      "Lo que ya está hecho se queda bien. Al seguir se vuelve a leer cada lista y se calcula lo que falta."));
}
const horaCupo = c => c && c.libera ? new Date(c.libera * 1000).toLocaleString(LOCALE, {day:"2-digit", month:"2-digit", hour:"2-digit", minute:"2-digit"}) : "mañana";
const card = (t, v, cls = "") => el("div", {className:"box card"}, el("div", {className:"muted small"}, t), el("div", {className:"v " + cls}, String(v)));

const EXC = {sin_genero:"sin_genero", sin_decada:"sin_decada", fuera_de_mix:"fuera_de_mix", falta_en_mix:"fuera_de_mix",
  decada_distinta:"decada_distinta", version_dudosa:"version_dudosa", misma_cancion:"misma_cancion",
  no_disponible:"no_disponible"};
const AVISOS_ABIERTOS = new Set();  // avisos largos desplegados (se conserva al repintar)
function pintarAvisos() {
  if (!E.avisos.length) { $("#avisos").replaceChildren(el("div", {className:"box"}, el("span", {className:"tag ok"}, "✓ Todo cuadra"))); return; }
  $("#avisos").replaceChildren(...E.avisos.map(a => {
    const clave = a.tipo + a.texto + a.lista, abierto = AVISOS_ABIERTOS.has(clave) || a.pistas.length <= 15;
    const ver = abierto ? a.pistas : a.pistas.slice(0, 10);
    return el("div", {className:"box av"},
    el("div", {className:"row"}, el("span", {className:"tag " + a.gravedad}, a.gravedad), el("h3", {}, `${a.texto}${a.lista ? " · " + a.lista : ""}`),
      el("span", {className:"muted"}, a.pistas.length ? `(${a.pistas.length})` : "")),
    el("ul", {}, ...ver.map(p => el("li", {}, `${p.t} · ${p.fecha || "?"} `,
      el("span", {className:"muted small"}, `(${p.fuente}${p.spotify && p.spotify !== p.fecha ? ", Spotify " + p.spotify : ""}) `),
      p.motivos && p.motivos.length ? el("span", {className:"aviso small"}, p.motivos.join(" · ") + " ") : "",
      ...versionBuena(p),
      link(p.id), " ",
      EXC[a.tipo] ? el("button", {className:"mini", title:"No volver a avisar de esta canción", onclick: async () => {
        await api("/api/excepcion", {tipo:EXC[a.tipo], id:p.id}); toast("Añadida a excepciones en rules.json"); cargar(); }},
        a.tipo === "version_dudosa" ? "es la buena" : a.tipo === "misma_cancion" ? "son distintas" :
        a.tipo === "no_disponible" ? "ignorar" : "excepción") : "",
      " ", el("button", {className:"mini", onclick: () => editarFecha(p)}, "fecha"),
      p.destino ? " " : "", p.destino ? botonMoverEpoca(p, a.lista) : "",
      ...(p.sugeridas || []).filter(s => s.lista).map(s => [" ", botonAnadir(p, s)]).flat()))),
    abierto ? "" : el("button", {className:"mini", style:"margin-top:6px", onclick: () => { AVISOS_ABIERTOS.add(clave); pintarAvisos(); }},
      `ver las ${a.pistas.length}`),
    a.tipo === "version_dudosa" || a.tipo === "no_disponible" ? accionesVersiones(a) : "");
  }));
}

// Lo que se sabe de la versión buena de una canción: disco original (MusicBrainz) y la buena en Spotify
function versionBuena(p) {
  const o = p.original, b = p.principal, out = [];
  if (o) out.push(el("span", {className:"small", title:"Según MusicBrainz"},
    `original: «${o.disco}» (${o.fecha}${o.single ? `, single ${o.single}` : ""}) `));
  else if (o === false) out.push(el("span", {className:"muted small"}, "(MusicBrainz no encuentra un disco de estudio anterior) "));
  if (b) out.push(el("span", {className:"ok small"}, `→ en Spotify: ${b.album} (${b.fecha ? b.fecha.slice(0, 4) : "?"}) `),
    enlaceSpotify("track", b.id, "escuchar la buena"), " · ");
  else if (b === false) out.push(el("span", {className:"muted small"}, p.copia ? "(no hay otra copia en Spotify) " : "(no hay otra versión mejor en Spotify) "));
  if (!b && p.buscar && (o || b === false || E.fuente !== "Spotify (API)"))
    out.push(enlaceSpotify("search", p.buscar, "buscar en Spotify", {title:"Busca la canción en Spotify: elige la buena y cámbiala a mano"}), " · ");
  return out;
}

// Versiones dudosas y canciones no disponibles: buscar la buena (MusicBrainz siempre; Spotify con la API) y cambiarla
function accionesVersiones(a) {
  const conApi = E.fuente === "Spotify (API)";
  const sinBuscar = a.pistas.filter(p => conApi ? p.principal === undefined : !p.copia && p.original === undefined);
  const conBuena = a.pistas.filter(p => p.principal);
  if (!conApi && !sinBuscar.length)
    return a.pistas.some(p => p.copia) ? el("div", {className:"muted small", style:"margin-top:8px"},
      "Para buscar y cambiar las copias por la versión buena, pulsa 'Spotify (API)' arriba.") : "";
  return el("div", {className:"row", style:"margin-top:10px"},
    sinBuscar.length ? el("button", {className:"mini pri", onclick: async () => {
      try { await api("/api/spotify/buscar_copias", {ids:sinBuscar.map(p => p.id)}); toast("Buscando…"); pintarSpotify(); } catch (e) { toast(e.message); } }},
      `Buscar la versión buena (${sinBuscar.length}, solo lectura)`) : "",
    conBuena.length ? el("button", {className:"mini pri", onclick: async () => {
      if (!confirm(`¿Cambiar ${conBuena.length} canciones por su versión buena en todas tus listas donde estén?\n\n` +
        "Cada una se pone en el mismo sitio y se quita la copia. Su fecha verificada se conserva. En las listas que no se " +
        "reordenan (las que guardan el orden en que añades) esas canciones pasarán a tener fecha de añadido de hoy.\n\n" +
        `Son unos ${conBuena.length * 6} cambios en Spotify: se para al llegar al límite diario y sigues otro día con este mismo botón.`)) return;
      try { await api("/api/spotify/cambiar_copias", {ids:conBuena.map(p => p.id)}); toast("Cambiando…"); pintarSpotify(); } catch (e) { toast(e.message); } }},
      `Cambiar por la buena (${conBuena.length})`) : "",
    el("span", {className:"muted small"}, conApi
      ? "Buscar mira el disco original en MusicBrainz (gratis) y esa versión en Spotify (1 lectura por canción). Cambiar gasta cupo de Spotify: unas 2 peticiones por lista en la que esté cada canción."
      : "Busca el disco original en MusicBrainz (gratis, 1 canción por segundo). Para cambiarla desde aquí, lee tus listas con 'Spotify (API)'; si no, usa «buscar en Spotify» y cámbiala a mano."));
}

// Añade la canción a la lista propuesta (género por sus artistas / época por su fecha), en su sitio cronológico
function botonAnadir(p, s) {
  if (E.fuente !== "Spotify (API)")
    return el("span", {className:"muted small", title:s.motivo + " · Pulsa 'Spotify (API)' arriba para añadirla desde aquí"}, `→ ¿${s.lista}?`);
  return el("button", {className:"mini pri", title:s.motivo, onclick: async () => {
    if (!confirm(`¿Añadir "${p.t}" a ${s.lista}?\n\n(${s.motivo}). Se coloca en su sitio cronológico.`)) return;
    try { await api("/api/spotify/anadir_a", {id:p.id, hacia:s.lista}); toast("Añadiendo…"); pintarSpotify(); }
    catch (e) { toast(e.message); } }}, `añadir a ${s.lista}`);
}

// Pasa la canción a la lista de época que le toca (solo leyendo de Spotify): se añade en su sitio y se quita de la otra
function botonMoverEpoca(p, desde) {
  if (E.fuente !== "Spotify (API)")
    return el("span", {className:"muted small", title:"Pulsa 'Spotify (API)' arriba para poder moverla desde aquí"}, `→ va en ${p.destino}`);
  return el("button", {className:"mini pri", onclick: async () => {
    if (!confirm(`¿Mover "${p.t}" de ${desde} a ${p.destino}?

Se añade a ${p.destino} en su sitio cronológico (allí su fecha de añadido será la de hoy) y se quita de ${desde}.`)) return;
    try { await api("/api/spotify/cambiar_epoca", {id:p.id, desde, hacia:p.destino}); toast("Moviendo…"); pintarSpotify(); }
    catch (e) { toast(e.message); } }}, `mover a ${p.destino}`);
}

// Si hay canciones con la fecha de Spotify sin verificar, avisa: ordenar las colocaría según esa fecha
function confirmarSinVerificar(n, quien) {
  if (!n) return {forzar:false};
  const r = prompt(`${quien} tiene ${n} canciones nuevas con la fecha de Spotify sin verificar: se colocarían según esa fecha, que puede estar mal.\n\n` +
    `Escribe 1 para revisarlas antes (Fechas por revisar → Nuevas), o 2 para ordenar igualmente.`, "1");
  if (r === "2") return {forzar:true};
  if (r === "1") { irA("ordenar", "#fechasBox"); $("#filtro").value = "nuevas"; cargarFechas(); }
  return null;
}
const dias = n => Math.max(1, Math.ceil(n / (E.cupo ? E.cupo.limite : 500)));

function pintarOrden() {
  const api_ = E.fuente === "Spotify (API)";
  const avisosDe = n => E.avisos.filter(a => a.lista === n).reduce((t, a) => t + a.pistas.length, 0);
  // cada lista, una tarjeta: su estado y su botón
  $("#tordenar").replaceChildren(...E.orden.map(o => {
    const nAv = avisosDe(o.lista);
    const estado = o.fija ? el("span", {className:"tag info"}, o.solo_lectura ? "solo lectura" : "no se reordena")
      : o.ordenada ? el("span", {className:"tag ok"}, "✓ ordenada")
      : el("span", {className:"tag aviso"}, o.en_lista_nueva ? "en una copia" : `${o.movidas} posiciones cambian`);
    const accion = api_ && o.en_lista_nueva ? el("button", {className:"pri", title:"Crea (o actualiza) en Spotify una lista con estas canciones ordenadas por fecha real",
        onclick: async () => {
          try { await api("/api/spotify/crear_ordenada", {lista:o.clave, idioma:IDIOMA}); toast("Creando la lista…"); pintarSpotify(); }
          catch (e) { toast(e.message); } }}, "Ordenar en una copia")
      : api_ && !o.fija && !o.ordenada ? el("button", {className:"pri", onclick: async () => {
        const f = confirmarSinVerificar(o.sin_verificar, o.lista); if (!f) return;
        if (!f.forzar && !confirm(`¿Ordenar ${o.lista} en Spotify? Se moverán ${o.movidas} canciones (no se borra ninguna).` +
          (o.peticiones > E.cupo.libres ? `\n\nSon ${o.peticiones} cambios y hoy quedan ${E.cupo.libres}: se para al llegar al límite y sigues otro día.` : ""))) return;
        try { await api("/api/spotify/aplicar", {lista:o.clave, forzar:f.forzar}); toast("Ordenando…"); pintarSpotify(); }
        catch (e) { toast(e.message); } }}, "Ordenar") : "";
    return el("div", {className:"tarjeta"},
      el("div", {className:"tcab"}, el("b", {className:"tnom"}, nombreLista(o.lista)), el("span", {className:"muted small"}, `${fmt(o.pistas)} canciones`)),
      el("div", {className:"row small"}, estado,
        !o.fija && !o.ordenada && o.peticiones != null ? el("span", {className:"muted"}, `${o.peticiones} cambios en Spotify${o.peticiones > (E.cupo ? E.cupo.limite : 500) ? ` (~${dias(o.peticiones)} días)` : ""}`) : "",
        !o.fija && o.sin_verificar ? el("span", {className:"tag aviso", title:"Fecha de Spotify sin revisar: ordenar las colocaría según esa fecha"}, `${o.sin_verificar} sin verificar`) : "",
        nAv ? el("span", {className:"tag aviso", title:"Avisos de esta lista en Lo que no cuadra"}, `⚠ ${nAv}`) : ""),
      el("div", {className:"tacc"}, accion,
        E.android ? "" : el("button", {className:"mini", onclick: async () => { await navigator.clipboard.writeText(await api("/api/txt?lista=" + encodeURIComponent(o.clave))); toast(`Copiadas ${o.pistas} canciones de ${o.lista}`); }}, "copiar"),
        E.android ? "" : el("a", {className:"small", href:"/api/txt?lista=" + encodeURIComponent(o.clave), download:o.lista + ".txt"}, "descargar")));
  }));
  // ordenar todas de una vez (se para sola al llegar al cupo diario y se sigue otro día)
  const pend = E.orden.filter(o => !o.fija && !o.ordenada && !o.en_lista_nueva), total = pend.reduce((s, o) => s + (o.peticiones || 0), 0);
  const sinVer = pend.reduce((s, o) => s + o.sin_verificar, 0), c = E.cupo || {libres:0, limite:500, usadas:0};
  $("#ordTodas").replaceChildren(
    el("div", {className:"row"}, el("b", {}, pend.length ? `${pend.length} listas por ordenar · ${total} cambios en Spotify` : "Todas las listas están ordenadas"),
      pend.length ? el("span", {className:"muted small"}, `(~${dias(total)} día${dias(total) > 1 ? "s" : ""} con el límite de ${c.limite}/día)`) : "",
      pend.length && E.bloqueado ? el("span", {className:"tag aviso"}, `Spotify bloqueado hasta ${E.bloqueado}`) : "",
      pend.length ? el("button", {className:"pri", disabled:!c.libres || !!E.bloqueado, onclick: async () => {
        const f = confirmarSinVerificar(sinVer, "Alguna lista"); if (!f) return;
        if (!f.forzar && !confirm(`¿Ordenar en Spotify ${pend.map(o => o.lista).join(", ")}?\n\nHoy caben ${c.libres} cambios; lo que no quepa queda apuntado para seguir otro día con un botón.` +
          (api_ ? "" : "\n\nAntes se leerán las listas de Spotify."))) return;
        try { await api("/api/spotify/ordenar_todas", {forzar:f.forzar}); toast("Ordenando…"); pintarSpotify(); } catch (e) { toast(e.message); } }},
        "Ordenar todas en Spotify") : ""),
    el("div", {className:"muted small", style:"margin-top:6px"},
      `Límite diario para que Spotify no bloquee la app: ${c.usadas}/${c.limite} cambios en las últimas 24 h` +
      (c.libres ? ` · quedan ${c.libres}` : ` · se libera a partir de ${horaCupo(c)}`) +
      ". Las canciones con fecha sin verificar se saltan salvo que digas ordenar igualmente."));
}
$("#guardarTxt").onclick = async () => { const r = await api("/api/guardar_txt", {}); toast(r.listas.length ? `Guardadas ${r.listas.length} en ${r.carpeta}` : "Nada que guardar: todo ordenado"); };
$("#recargar").onclick = () => cargar(true);
$("#importar").onclick = () => $("#importarArchivo").click();
$("#importarArchivo").onchange = async ev => {
  const fs = [...ev.target.files]; ev.target.value = "";
  let listas = false, escuchas = false;
  const avisos = [];  // uno por archivo; con varios, se enseñan uno detrás de otro
  for (const f of fs) {  // varios a la vez: los JSON sueltos del historial de Spotify o sus tres zips
    toast(`Importando ${f.name}…`);
    try {
      const r = await fetch("/api/importar", {method:"POST", headers:{"X-Chronify":"1", "X-Nombre":encodeURIComponent(f.name)}, body:f});
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || r.status);
      if (j.escuchas == null) { listas = true; avisos.push(`Importado ${j.nombre}: ${j.listas} listas`); continue; }
      escuchas = true;
      // qué se ha importado de cada paquete de Spotify (cuenta, historial ampliado, técnico)
      const partes = [];
      if (j.nuevas || !j.tecnico) partes.push(`${fmt(j.nuevas)} escuchas nuevas (${fmt(j.total)} en total)`);
      if (j.biblioteca) partes.push(`biblioteca: ${fmt(j.biblioteca[0])} canciones, ${fmt(j.biblioteca[1])} discos, ${fmt(j.biblioteca[2])} artistas`);
      if (j.marquee) partes.push(`Marquee: ${fmt(j.marquee)} artistas`);
      if (j.busquedas) partes.push(`${fmt(j.busquedas)} búsquedas`);
      if (j.tecnico) partes.push("información técnica: no se usa");
      avisos.push(`${j.nombre}: ${partes.join(" · ")}`);
    } catch (e) { avisos.push("No se pudo importar: " + e.message); }
  }
  avisos.forEach((m, i) => setTimeout(() => toast(m), i * 2700));
  if (listas) cargar();
  if (escuchas) cargarEscuchas();  // en Estadísticas → Tus escuchas
};

async function editarFecha(p) {
  const f = prompt(`Fecha original de\n${p.t}\n(AAAA, AAAA-MM o AAAA-MM-DD)`, p.fecha || "");
  if (f === null || !/^\d{4}(-\d{2}(-\d{2})?)?$/.test(f.trim())) { if (f !== null) toast("Formato no válido"); return; }
  await api("/api/fecha", {id:p.id, fecha:f.trim()}); toast("Fecha guardada"); cargar(); if ($("#fechasBox").open) cargarFechas();
}

let FECHAS = [];
async function cargarFechas() {
  FECHAS = await api("/api/fechas?filtro=" + $("#filtro").value);
  if (!FECHAS.length) return $("#tfechas").replaceChildren(el("tr", {}, el("td", {colSpan:5, className:"muted"}, "✓ Nada que revisar con este filtro.")));
  $("#tfechas").replaceChildren(...FECHAS.slice(0, 1500).map(p => el("tr", {},
    el("td", {}, p.t, el("div", {className:"muted small"}, p.album)),
    el("td", {}, p.fecha || "?"), el("td", {className:"muted small"}, p.fuente + (p.aprox ? " · aprox" : "")),
    el("td", {className:"muted small"}, p.spotify),
    el("td", {className:"row"}, el("button", {className:"mini", onclick: () => editarFecha(p)}, "editar"),
      el("button", {className:"mini", title:"La fecha actual es correcta", onclick: async () => {
        await api("/api/fecha", {id:p.id, fecha:p.fecha}); toast("Marcada como verificada"); cargar(); cargarFechas(); }}, "es correcta"), link(p.id)))));
}
$("#filtro").onchange = cargarFechas;

$("#mbBuscar").onclick = async () => {
  if (!FECHAS.length) return toast("No hay canciones en la tabla");
  if (FECHAS.length > 300 && !confirm(`Son ${FECHAS.length} canciones (~${Math.ceil(FECHAS.length * 2.3 / 60)} min). ¿Seguir?`)) return;
  await api("/api/mb", {ids: FECHAS.map(p => p.id)}); vigilarMB();
};
$("#mbCancelar").onclick = () => api("/api/mb", {cancelar:true});
let MB_T0 = null;  // [instante, hechos] al empezar a vigilar, para estimar el tiempo restante
async function vigilarMB() {
  let m;
  try { m = await api("/api/mb"); } catch (e) { return setTimeout(vigilarMB, 3000); }
  $("#mbCancelar").disabled = !m.activo; $("#mbBuscar").disabled = m.activo;
  $("#mbProg").textContent = m.error ? "Error: " + m.error : "";
  const pct = m.total ? Math.round(100 * m.hechos / m.total) : 0;
  $("#mbBarra").style.display = m.activo || m.total ? "block" : "none";
  $("#mbRelleno").style.width = pct + "%";
  $("#mbTitulo").textContent = m.activo ? `Buscando en MusicBrainz… ${m.hechos}/${m.total} (${pct}%)`
    : m.total ? `MusicBrainz terminado: ${m.hechos}/${m.total}` : "";
  $("#mbActual").textContent = m.activo ? "Ahora: " + m.actual : "Revisa abajo las propuestas y pulsa Guardar.";
  if (m.activo) {
    if (!MB_T0 || m.hechos < MB_T0[1]) MB_T0 = [Date.now(), m.hechos];
    const hechos = m.hechos - MB_T0[1], seg = (Date.now() - MB_T0[0]) / 1000;
    const resto = hechos > 2 ? (m.total - m.hechos) * seg / hechos : (m.total - m.hechos) * 3.5;  // ~3 peticiones/canción a 1/s
    $("#mbQueda").textContent = `· quedan ~${Math.max(1, Math.round(resto / 60))} min (puedes usar otras pestañas)`;
  } else { MB_T0 = null; $("#mbQueda").textContent = ""; }
  $("#mbInd").textContent = m.activo ? `${pct}%` : "";  // indicador en el título de Fechas por revisar
  pintarMB(m.propuestas);
  if (m.activo) setTimeout(vigilarMB, 1500);
}
// Elección del usuario por id (true/false); se conserva aunque la lista se repinte mientras busca
const MB_ELEGIDAS = new Map();
const anioDe = f => parseInt((f || "").slice(0, 4)) || 0;
// Dudosa: retrasa la fecha actual más de 2 años (MusicBrainz suele fallar con recopilatorios/regrabaciones),
// o la propuesta sale de Spotify y MusicBrainz dice otro año (Spotify a veces trae fechas anteriores erróneas)
const dudosa = p => (p.actual && anioDe(p.propuesta) - anioDe(p.actual) > 2) || (p.mb && anioDe(p.propuesta) !== anioDe(p.mb));
const marcada = p => MB_ELEGIDAS.has(p.id) ? MB_ELEGIDAS.get(p.id) : !dudosa(p);
function pintarMB(props) {
  const cambian = props.filter(p => p.cambia);
  if (!props.length) { $("#mbRes").style.display = "none"; return; }
  $("#mbRes").style.display = "block";
  const nDudosas = cambian.filter(dudosa).length;
  $("#mbRes").replaceChildren(
    el("div", {className:"row"}, el("b", {}, `${cambian.length} propuestas cambian de año`), el("span", {className:"muted small"}, `(${props.length - cambian.length} confirman el año actual)`),
      el("button", {className:"pri mini", onclick: async () => {
        const items = props.filter(p => !p.cambia || marcada(p)).filter(p => p.propuesta).map(p => ({id:p.id, fecha:p.propuesta, fuente:"musicbrainz"}));
        await api("/api/fecha", {items}); toast(`Guardadas ${items.length} fechas`); MB_ELEGIDAS.clear(); cargar(); cargarFechas(); }}, "Guardar marcadas + confirmadas")),
    nDudosas ? el("div", {className:"aviso small", style:"margin-top:6px"}, `${nDudosas} dudosas (en naranja, desmarcadas): retrasan la fecha más de 2 años o Spotify y MusicBrainz no coinciden; revísalas con "abrir" antes de marcarlas.`) : "",
    el("table", {}, el("tbody", {}, ...cambian.map(p => el("tr", {},
      el("td", {}, el("input", {type:"checkbox", checked:marcada(p), onchange: e => MB_ELEGIDAS.set(p.id, e.target.checked)})),
      el("td", {style: dudosa(p) ? "color:var(--warn)" : ""}, p.t), el("td", {className:"muted small"}, `ahora ${p.actual || "?"}`),
      el("td", {}, el("b", {style: dudosa(p) ? "color:var(--warn)" : ""}, p.propuesta)), el("td", {className:"muted small"}, `MB ${p.mb || "-"} · Spotify ${p.spotify}`), el("td", {}, link(p.id)))))));
}

const spTarea = (url, body) => async () => { try { await api(url, body || {}); } catch (e) { toast(e.message); } pintarSpotify(); };

async function pintarSpotify() {
  let s;
  try { s = await api("/api/spotify"); } catch (e) { $("#spEstado").textContent = "Error: " + e.message; return; }
  // Al abrir: si Spotify está conectado se lee de ahí (solo las listas que han cambiado desde la última vez)
  if (AUTO_LEER && E) {
    AUTO_LEER = false;
    // con el cupo del día gastado no se lee: Spotify también cuenta las lecturas y bloquearía la app 24 h
    if (s.conectado && !(s.cuenta && s.cuenta.error) && !s.bloqueado && !s.activo && E.fuente !== "Spotify (API)" && (!E.cupo || E.cupo.libres > 0)) {
      try { await api("/api/spotify/leer", {}); } catch (e) { /* se queda con el zip */ }
      return pintarSpotify();
    }
  }
  // Resumen: botón de leer y progreso de la tarea en curso
  if (s.bloqueado) {  // Spotify ha castigado a la app por exceso de peticiones: no se puede usar hasta esa hora
    $("#leerSp").replaceChildren(el("span", {className:"tag aviso", title:"Usa el zip de Exportify mientras tanto"},
      `Spotify bloqueado hasta ${s.bloqueado} (demasiadas peticiones)`));
  } else $("#leerSp").replaceChildren(s.conectado
    ? el("button", {className:"pri", disabled:s.activo, onclick:spTarea("/api/spotify/leer")}, "Spotify (API)")
    : el("span", {className:"muted small"}, "Spotify: sin conectar (Ajustes)"),
    s.activo ? el("span", {className:"tag info", style:"margin-left:8px"}, s.tarea + "…") : "",
    s.activo && (s.tarea === "aplicar" || s.tarea === "buscar_copias") ? el("button", {className:"mini", style:"margin-left:8px", onclick:spTarea("/api/spotify/cancelar")}, "Cancelar") : "");
  const logSp = () => [
    s.activo ? el("span", {className:"tag info"}, (s.tarea === "aplicar" ? "Ordenando en Spotify" : s.tarea) + "…") : "",
    s.activo && (s.tarea === "aplicar" || s.tarea === "buscar_copias") ? el("button", {className:"mini", style:"margin-left:8px", onclick:spTarea("/api/spotify/cancelar")}, "Cancelar") : "",
    s.error ? el("div", {className:"error small", style:"margin-top:8px"}, "Spotify: " + s.error) : "",
    s.log.length ? el("pre", {className:"muted small", style:"white-space:pre-wrap;margin:8px 0 0"}, s.log.join("\n")) : ""];
  $("#spLog").replaceChildren(...logSp().slice(2));
  $("#spLogOrd").replaceChildren(...logSp());
  $("#spLogOrd").style.display = s.activo || ((s.error || s.log.length) && s.tarea === "aplicar") ? "block" : "none";
  $("#spLoginError").textContent = s.login_error && !s.conectado ? "Último error al conectar: " + s.login_error : "";
  // Ajustes
  $("#cid").placeholder = s.client_id ? `guardado: ${s.client_id_corto}` : "pega aquí el Client ID de tu app";
  $("#redirect").textContent = s.redirect;
  $("#spEstado").replaceChildren(!s.client_id ? el("span", {className:"tag aviso"}, "falta el Client ID")
    : s.bloqueado ? el("span", {className:"tag aviso"}, `bloqueado por Spotify hasta ${s.bloqueado}`)
    : s.conectado && s.cuenta && s.cuenta.error ? el("span", {}, el("span", {className:"tag aviso"}, "conectado, pero sin acceso a la API"),
        el("div", {className:"muted small", style:"margin-top:6px"}, s.cuenta.error))
    : s.conectado ? el("span", {className:"tag ok"}, "conectado") : el("span", {className:"tag"}, "sin conectar"));
  // el resumen plegado dice lo mismo que el estado de dentro (sin Premium: conectado pero sin API)
  const sinApi = s.conectado && ((s.cuenta && s.cuenta.error) || s.bloqueado);
  $("#spResumen").replaceChildren(sinApi ? el("span", {className:"tag aviso"}, "sin acceso a la API")
    : s.conectado ? el("span", {className:"tag ok"}, "conectado") : "");
  if (!SP_PLEGADO_HECHO) { SP_PLEGADO_HECHO = true; $("#spBox").open = !!s.conectado && !sinApi; }  // plegada si no está conectada o no sirve
  $("#spConectar").style.display = s.client_id && !s.conectado ? "" : "none";
  $("#spDesconectar").style.display = s.conectado ? "" : "none";
  $("#spProbar").disabled = !s.conectado || s.activo;
  const p = s.prueba;
  $("#spPrueba").replaceChildren(s.activo && s.tarea === "probar" ? el("span", {className:"tag info"}, "probando…")
    : p ? el("span", {className:"tag " + (p.conserva_added_at ? "ok" : "error")},
        (p.conserva_added_at ? "OK: mover conserva la fecha de añadido" : "Mover CAMBIA la fecha de añadido") + ` (${p.fecha || ""})`)
    : el("span", {className:"muted small"}, "sin hacer"));
  if (s.activo) { SP_ACTIVO = true; setTimeout(pintarSpotify, 1500); }
  else if (SP_ACTIVO) {  // al acabar leer/aplicar/mover, refresca todo
    SP_ACTIVO = false;
    if (s.error) toast("Spotify: " + s.error);
    else { cargar(); if (s.tarea === "cambiar_epoca" || s.tarea === "anadir_a") toast(s.log[s.log.length - 1] ? "Hecho: " + s.log[0] : "Hecho"); }
  }
}
let SP_ACTIVO = false, AUTO_LEER = true, SP_PLEGADO_HECHO = false;

$("#cidGuardar").onclick = async () => {
  const v = $("#cid").value.trim();
  if (!v) return toast("Pega el Client ID");
  try { await api("/api/spotify/client_id", {client_id:v}); $("#cid").value = ""; toast("Client ID guardado"); } catch (e) { toast(e.message); }
  pintarSpotify();
};
$("#redirectCopiar").onclick = () => navigator.clipboard.writeText($("#redirect").textContent).then(() => toast("Copiada"));
$("#spDesconectar").onclick = async () => { await api("/api/spotify/desconectar", {}); toast("Desconectado"); pintarSpotify(); };
$("#spProbar").onclick = spTarea("/api/spotify/probar");
$("#dataGuardar").onclick = async () => {
  try { await api("/api/ajustes", {data_dir:$("#dataDir").value}); toast("Guardado"); cargar(true); } catch (e) { toast(e.message); }
};
async function cargarAjustes() {
  const a = await api("/api/ajustes"); $("#dataDir").value = a.data_dir;
  $("#ghToken").placeholder = a.github_token ? "guardado (pega otro para cambiarlo)" : "github_pat_…";
}
$("#ghGuardar").onclick = async () => {
  try { await api("/api/ajustes", {github_token:$("#ghToken").value.trim()}); $("#ghToken").value = ""; toast("Token guardado"); }
  catch (e) { toast(e.message); }
  cargarAjustes(); comprobarVersion(true);
};
$("#verBuscar").onclick = () => comprobarVersion(true);

// ───────────────────────── Sincronizar ─────────────────────────
// Un solo recuadro: ¿con qué? (cable, Wi-Fi o copia) y solo los pasos que tocan en este dispositivo (PC, móvil o web).
const plataforma = () => document.body.classList.contains("web") ? "web" : document.body.classList.contains("android") ? "android" : "pc";
let SINC_MODO = null;
const RESULTADO = {cable: null, wifi: null};  // {recibido:[], enviado:[], t}
function pintarModoSinc() {
  const plat = plataforma();
  let modo = SINC_MODO;
  if (!modo) { try { modo = localStorage.getItem("chronify_sinc_modo"); } catch (e) {} }
  if (plat === "web") modo = "copia";  // desde el navegador solo se puede con una copia
  if (!["cable", "wifi", "copia"].includes(modo)) modo = plat === "android" ? "wifi" : "cable";
  SINC_MODO = modo;
  $("#sincModos").style.display = plat === "web" ? "none" : "";
  document.querySelectorAll("#sincModos [data-modo]").forEach(b => b.classList.toggle("on", b.dataset.modo === modo));
  document.querySelectorAll(".sincPanel").forEach(p => p.classList.toggle("on", p.dataset.modo === modo));
  // el formulario de conectar: en el PC es el paso 2; en el móvil va plegado bajo «Conectar a otro»
  const hueco = plat === "android" ? $("#wfHuecoMovil") : $("#wfHuecoPc");
  if ($("#wfForm").parentElement !== hueco) hueco.append($("#wfForm"));
  pintarResultado();
}
document.querySelectorAll("#sincModos [data-modo]").forEach(b => b.onclick = () => {
  SINC_MODO = b.dataset.modo;
  try { localStorage.setItem("chronify_sinc_modo", SINC_MODO); } catch (e) {}
  pintarModoSinc();
  if (SINC_MODO === "cable") pintarSinc(true); else if (SINC_MODO === "wifi") pintarWifi();
});
// Resultado igual por cable y por Wi-Fi: lo que ha llegado aquí y lo que se ha mandado al otro
function pintarResultado() {
  const r = RESULTADO[SINC_MODO], cosas = l => l && l.length ? l.join(", ") : "nada nuevo";
  const apk = W && W.apk_listo && plataforma() === "android" ? W.apk_listo : null;
  $("#sincRes").replaceChildren(
    r ? el("div", {className:"resultado small"}, el("b", {className:"ok"}, "✓ Sincronizado"), el("span", {className:"muted"}, ` ${r.t}`),
      " · ", el("span", {}, `Recibido: ${cosas(r.recibido)}`), " · ", el("span", {}, `Enviado: ${cosas(r.enviado)}`)) : "",
    apk ? el("button", {className:"pri grande", style:"margin-top:10px", onclick: () => { location.href = "/android/instalar"; }},
      `Instalar versión ${apk}`) : "");
}

// Por cable (solo en el PC): adb con el móvil conectado
async function pintarSinc(comprobarMovil) {
  let x;
  try { x = await api("/api/sincronizar" + (comprobarMovil ? "?movil=1" : "")); } catch (e) { return; }
  if (x.ultima) RESULTADO.cable = {recibido: x.ultima.pc, enviado: x.ultima.movil, t: x.ultima.t};
  $("#sincEstado").replaceChildren(x.activo ? el("span", {className:"tag info"}, x.paso || "sincronizando…")
    : x.error ? el("span", {className:"tag aviso"}, x.error)
    : x.conectado === false ? el("span", {className:"muted"}, x.motivo)
    : x.conectado ? el("span", {className:"tag ok"}, "móvil conectado") : "");
  $("#sincAhora").disabled = x.activo;
  pintarResultado();
  if (x.activo) { SINC_ACTIVA = true; setTimeout(pintarSinc, 1000); }
  else if (SINC_ACTIVA) { SINC_ACTIVA = false; if (!x.error) { toast("Sincronizado"); cargar(); } }
}
let SINC_ACTIVA = false;
$("#sincAhora").onclick = async () => { try { await api("/api/sincronizar", {}); } catch (e) { toast(e.message); } pintarSinc(); };
document.querySelector('#nav button[data-s="ajustes"]').addEventListener("click", () => {
  pintarModoSinc();
  if (SINC_MODO === "cable" && plataforma() === "pc") pintarSinc(true);  // ¿hay móvil?
  pintarWifi(); cargarTusListas();
});
document.querySelectorAll(".sincRestaurar").forEach(b => b.onclick = () => $("#copiaArchivo").click());

async function comprobarVersion(forzar) {
  let u;
  try { u = await api("/api/actualizacion" + (forzar ? "?forzar=1" : "")); } catch (e) { return; }
  $("#verActual").textContent = "v" + u.actual;
  $("#verResumen").textContent = u.hay ? `v${u.actual} · hay una versión nueva` : `v${u.actual}`;
  $("#verEstado").replaceChildren(u.error ? el("span", {className:"tag aviso"}, u.error)
    : u.hay ? el("span", {className:"tag ok"}, `hay una versión nueva: v${u.ultima}`)
    : el("span", {className:"tag"}, "tienes la última" + (forzar ? " (comprobado ahora)" : "")));
  pintarUpd(u);
  if (forzar && !u.error && !u.hay) toast("Ya tienes la última versión");
}
function pintarUpd(u) {
  const box = $("#upd");
  if (!u.hay && !u.activo && !u.hecho && !u.error_aplicar) { box.style.display = "none"; return; }
  box.style.display = "block";
  if (u.activo || u.hecho) {
    box.replaceChildren(el("b", {}, u.hecho ? `Actualizado a v${u.hecho}. Reiniciando…` : "Actualizando Chronify…"),
      el("pre", {className:"muted small", style:"white-space:pre-wrap;margin:8px 0 0"}, (u.log || []).join("\n")),
      el("div", {className:"barra"}, el("div", {style:`width:${u.hecho ? 100 : 50}%`})));
    if (u.hecho && u.instalacion === "apk") location.href = "/android/instalar";  // instalador de Android
    else if (u.hecho) esperarReinicio(u.hecho); else setTimeout(async () => pintarUpd(await api("/api/actualizacion")), 1000);
    return;
  }
  const notas = el("pre", {className:"small", style:"white-space:pre-wrap;display:none;margin:10px 0 0;max-height:300px;overflow:auto"}, u.notas || "");
  box.replaceChildren(
    el("div", {className:"row"}, el("b", {}, `Nueva versión de Chronify: v${u.ultima}`), el("span", {className:"muted small"}, `(tienes v${u.actual})`),
      el("button", {className:"mini", onclick: () => notas.style.display = notas.style.display ? "" : "none"}, "ver novedades"),
      el("button", {className:"pri", onclick: actualizarYa}, "Actualizar ahora")),
    el("div", {className:"muted small", style:"margin-top:6px"}, u.instalacion === "apk"
      ? "Se descarga el APK nuevo y Android te pide instalarlo. Tus datos se conservan."
      : u.instalacion === "git"
      ? "Se hará git pull. Tus fechas y ajustes se conservan."
      : "Se descarga e instala sola. Se conservan tu .env, la caché, tus fechas y tus excepciones; Chronify se reinicia al acabar."),
    u.error_aplicar ? el("div", {className:"error small", style:"margin-top:6px"}, "Error al actualizar: " + u.error_aplicar) : "",
    notas);
}
async function actualizarYa() {
  if (!confirm("¿Actualizar Chronify ahora? Tarda unos segundos y se reinicia solo.")) return;
  try { await api("/api/actualizacion/aplicar", {}); } catch (e) { return toast(e.message); }
  pintarUpd(await api("/api/actualizacion"));
}
async function esperarReinicio(nueva) {  // la instancia nueva arranca en el mismo puerto; al responder, recarga
  for (let i = 0; i < 60; i++) {
    await new Promise(r => setTimeout(r, 1000));
    try { const v = await api("/api/version"); if (v.version === nueva) return location.reload(); } catch (e) {}
  }
  toast("No ha vuelto a arrancar: cierra la ventana y abre Chronify con el acceso directo");
}
// ───────────────────────── Historial (Ajustes) ─────────────────────────
$("#historialBox").addEventListener("toggle", () => { if ($("#historialBox").open) cargarHistorial(); });
$("#fechasBox").addEventListener("toggle", () => { if ($("#fechasBox").open) cargarFechas(); });
const TIPOS_HIST = {fecha:"fecha", artista:"país", excepcion:"excepción", spotify:"Spotify", listas:"listas"};
async function cargarHistorial() {
  const h = await api("/api/historial");
  $("#thist").replaceChildren(...(h.length ? h.map(e => el("tr", {style: e.deshecha ? "opacity:.5" : ""},
    el("td", {className:"muted small", style:"white-space:nowrap"}, e.t),
    el("td", {}, el("span", {className:"tag", style:"margin-right:6px"}, TIPOS_HIST[e.tipo] || e.tipo), e.texto,
      e.deshecha ? el("span", {className:"muted small"}, " (deshecho)") : ""),
    el("td", {}, (e.tipo === "fecha" || e.tipo === "artista") && !e.deshecha && !e.deshace
      ? el("button", {className:"mini", onclick: async () => {
          try { await api("/api/historial/deshacer", {uid:e.uid}); toast("Deshecho"); cargarHistorial(); cargar(); } catch (x) { toast(x.message); } }}, "deshacer")
      : ""))) : [el("tr", {}, el("td", {className:"muted", colSpan:3}, "Todavía no hay cambios apuntados."))]));
}

// ───────────────────────── Estadísticas ─────────────────────────

async function pintarCopia() {
  if (document.body.classList.contains("web")) { $("#copiaEstado").textContent = "en este navegador"; return; }
  let c;
  try { c = await api("/api/copia"); } catch (e) { return; }
  $("#copiaEstado").replaceChildren(c.ultima
    ? el("span", {title:c.ultima.ruta}, c.ultima.fecha + " ", el("span", {className:"muted"}, "en " + c.carpeta))
    : el("span", {className:"tag aviso"}, "ninguna todavía"));
}
$("#copiaRestaurar").onclick = () => $("#copiaArchivo").click();
$("#copiaArchivo").onchange = async ev => {
  const f = ev.target.files[0];
  ev.target.value = "";
  if (!f || !confirm(`¿Restaurar la copia ${f.name}? SUSTITUYE tus datos actuales de este dispositivo ` +
    "(fechas, tus listas, excepciones, sesión de Spotify, cachés) por los de la copia: no los junta.")) return;
  try {
    const r = await fetch("/api/copia/restaurar", {method:"POST", headers:{"X-Chronify":"1"}, body:f});
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.status);
    toast("Copia restaurada"); cargar(); pintarSpotify();
  } catch (e) { toast("No se pudo restaurar: " + e.message); }
};
$("#copiaAhora").onclick = async () => {
  if (document.body.classList.contains("web")) {  // web: la copia se descarga
    const r = await fetch("/api/copia", {method:"POST", headers:{"Content-Type":"application/json", "X-Chronify":"1"}, body:"{}"});
    if (!r.ok) return toast("No se pudo hacer la copia");
    const nombre = ((r.headers.get("Content-Disposition") || "").match(/filename="(.+)"/) || [])[1] || "chronify-copia.zip";
    return descargarArchivo(await r.blob(), nombre);
  }
  $("#copiaAhora").disabled = true;
  try { const r = await api("/api/copia", {}); toast(`Copia hecha: ${r.archivos} archivos, ${fmt(r.kb)} KB`); }
  catch (e) { toast(e.message); }
  $("#copiaAhora").disabled = false;
  pintarCopia();
};


// ───────────────────────── Ajustes → Tus listas (rules.json) ─────────────────────────
// Papeles con nombres generales; por dentro se guardan con las claves de siempre (mix, idiomas, friki, decadas, generos,
// ignorar, no_reordenar, solo_lectura, copia_ordenada). Canciones que te gustan es una lista más: la única diferencia es
// que Spotify no deja reordenarla en su sitio, así que su «ordenar» solo puede ser en una copia.
const PAPELES = [["", "Normal"], ["mix", "General: reúne otras listas"], ["parte", "Parte de la general"],
  ["epoca", "Época (años)"], ["genero", "Género o estilo"], ["ignorar", "Ignorar: no se lee"]];
// Las mismas opciones para todas; en las que Spotify no deja reordenar (Canciones que te gustan) «En su sitio» sale desactivada
const ORDENAR = [["si", "En su sitio"], ["no", "No, la deja igual"], ["copia", "En una copia nueva"]];
let TL = null, TL_IGNORADAS = false;
async function cargarTusListas() {
  try { TL = await api("/api/reglas"); } catch (e) { $("#tlEstado").textContent = "Error: " + e.message; return; }
  const papel = n => n === TL.mix ? "mix" : TL.idiomas.includes(n) ? "parte" : n in TL.decadas ? "epoca"
    : TL.generos.includes(n) ? "genero" : TL.ignorar.includes(n) ? "ignorar" : "";
  if (!TL.listas.length) {
    $("#tlListas").replaceChildren(vacio("Primero carga tus listas (Ordenar).", "Ir a Ordenar", irAOrdenar));
    $("#tlResumen").textContent = "";
    return;
  }
  // las ignoradas no estorban: solo salen si las pides (para dejar de ignorarlas)
  const ignoradas = TL.listas.filter(l => papel(l.nombre) === "ignorar");
  const ver_ = $("#tlVerIgnoradas");
  ver_.hidden = !ignoradas.length;
  ver_.textContent = TL_IGNORADAS ? "Ocultar las ignoradas" : `Mostrar las ignoradas (${ignoradas.length})`;
  ver_.onclick = ev => { ev.preventDefault(); TL_IGNORADAS = !TL_IGNORADAS; cargarTusListas(); };
  const conf = TL.listas.filter(l => papel(l.nombre) && papel(l.nombre) !== "ignorar").length;
  $("#tlResumen").textContent = conf ? `· ${conf} con papel` : "· sin configurar";
  $("#tlListas").replaceChildren(...TL.listas.map(l => {
    const sel = el("select", {}, ...PAPELES.map(([v, t]) => el("option", {value:v}, t)));
    sel.value = papel(l.nombre);
    const rango = TL.decadas[l.nombre] || [null, null];
    const desde = el("input", {type:"number", placeholder:"desde", value:rango[0] ?? ""});
    const hasta = el("input", {type:"number", placeholder:"hasta", value:rango[1] ?? ""});
    const anios = el("span", {className:"row", style:"gap:6px"}, "Años", desde, "–", hasta);
    const libre = el("input", {type:"checkbox", className:"tlLibre", checked: l.nombre === TL.friki && TL.idiomas.includes(l.nombre),
      onchange: () => { if (libre.checked) document.querySelectorAll(".tlLibre").forEach(c => { if (c !== libre) c.checked = false; }); }});
    const libreEt = el("label", {className:"small", title:"Sus canciones no tienen por qué estar en una lista de género ni de época"},
      libre, " sin exigir género ni época");
    const ord = el("select", {title:"Si Chronify la ordena por fecha, y cómo"}, ...ORDENAR.map(([v, t]) =>
      el("option", {value:v, disabled: v === "si" && !l.en_su_sitio, title: v === "si" && !l.en_su_sitio ? "Spotify no deja reordenarla" : ""}, t)));
    ord.value = TL.copia_ordenada.includes(l.nombre) ? "copia"
      : !l.en_su_sitio || TL.no_reordenar.includes(l.nombre) || TL.solo_lectura.includes(l.nombre) ? "no" : "si";
    const extra = el("div", {className:"tlExtra"}, anios, libreEt);
    const ver = () => {
      anios.style.display = sel.value === "epoca" ? "" : "none";
      libreEt.style.display = sel.value === "parte" ? "" : "none";
      extra.style.display = sel.value === "epoca" || sel.value === "parte" ? "" : "none";
      ord.disabled = sel.value === "ignorar";
    };
    sel.onchange = () => { ver(); if (sel.value === "mix") $("#tlListas").querySelectorAll(".tlFila").forEach(f => { if (f._papel && f._papel !== sel && f._papel.value === "mix") { f._papel.value = ""; f._ver(); } }); };
    ver();
    const fila = el("div", {className:"tlFila"},
      el("div", {className:"tlNombre", title:l.nombre}, nombreLista(l.nombre), el("small", {}, l.n == null ? "" : fmt(l.n))), sel, ord, extra);
    fila.hidden = papel(l.nombre) === "ignorar" && !TL_IGNORADAS;
    fila._papel = sel; fila._ver = ver;
    fila._leer = () => ({nombre:l.nombre, papel:sel.value, desde:desde.value, hasta:hasta.value, libre:libre.checked, ordenar:ord.value});
    return fila;
  }));
  $("#tlGuardar").className = "";  // pasa a principal al cambiar algo
  const sinNada = !TL.mix && !TL.idiomas.length && !Object.keys(TL.decadas).length && !TL.generos.length;
  $("#tlEstado").textContent = sinNada ? "Sin configurar: se ordena cualquier lista, pero no se comprueba nada entre listas." : "";
}
$("#tlListas").addEventListener("change", () => { $("#tlGuardar").className = "pri"; });
$("#tlListas").addEventListener("input", () => { $("#tlGuardar").className = "pri"; });
$("#tlGuardar").onclick = async () => {
  const filas = [...$("#tlListas").querySelectorAll(".tlFila")].filter(f => f._leer).map(f => f._leer());
  const de = p => filas.filter(f => f.papel === p).map(f => f.nombre);
  const activas = filas.filter(f => f.papel !== "ignorar"), vistas = new Set(filas.map(f => f.nombre));
  const cuerpo = {
    mix:(filas.find(f => f.papel === "mix") || {}).nombre || "", idiomas:de("parte"),
    friki:(filas.find(f => f.papel === "parte" && f.libre) || {}).nombre || "", generos:de("genero"), ignorar:de("ignorar"),
    decadas:Object.fromEntries(filas.filter(f => f.papel === "epoca").map(f => [f.nombre, [f.desde || null, f.hasta || null]])),
    copia_ordenada:activas.filter(f => f.ordenar === "copia").map(f => f.nombre),
    // «no»: las de solo lectura siguen así; las demás conservan su orden (no_reordenar)
    no_reordenar:activas.filter(f => f.ordenar === "no" && !TL.solo_lectura.includes(f.nombre)).map(f => f.nombre),
    solo_lectura:TL.solo_lectura.filter(n => !vistas.has(n) || (filas.find(f => f.nombre === n) || {}).ordenar !== "si")};
  // las ignoradas conservan cómo se ordenaban (por si dejas de ignorarlas)
  for (const n of TL.no_reordenar) if (de("ignorar").includes(n)) cuerpo.no_reordenar.push(n);
  for (const n of TL.copia_ordenada) if (de("ignorar").includes(n)) cuerpo.copia_ordenada.push(n);
  try {
    const r = await api("/api/reglas", cuerpo);
    toast("Guardado");
    if (r.recargar) {  // ignorar/dejar de ignorar: hay que volver a leer las listas
      if (E && E.fuente === "Spotify (API)") { if (!E.cupo || E.cupo.libres > 0) { await api("/api/spotify/leer", {}).catch(() => {}); pintarSpotify(); } }
      else await cargar(true);
    } else await cargar();
    cargarTusListas();
  } catch (e) { toast(e.message); }
};

// ── ir a otra pestaña (y abrir lo plegado donde está lo que se busca) ──
const irA = (s, foco) => {
  document.querySelector(`#nav button[data-s="${s}"]`).click();
  if (!foco) return;
  const x = $(foco), d = x && (x.tagName === "DETAILS" ? x : x.closest("details"));
  if (d && !d.open) d.open = true;
  setTimeout(() => x && x.scrollIntoView({block:"start"}), 50);
};
document.querySelectorAll(".irTusListas").forEach(a => a.onclick = ev => { ev.preventDefault(); irA("ajustes", "#tusListas"); });
document.querySelectorAll(".selIdioma").forEach(s => { s.value = IDIOMA; s.onchange = () => cambiarIdioma(s.value); });

// ── guía de inicio: la primera vez en cada dispositivo; se puede volver a ver desde Ajustes → Acerca de ──
let GUIA = 0;
const PASOS_GUIA = document.querySelectorAll("#guia .gpaso").length;
function pintarGuia() {
  document.querySelectorAll("#guia .gpaso").forEach((p, i) => p.classList.toggle("on", i === GUIA));
  $("#gPuntos").replaceChildren(...[...Array(PASOS_GUIA)].map((_, i) => el("i", {className: i === GUIA ? "on" : ""})));
  $("#gAtras").style.visibility = GUIA ? "visible" : "hidden";
  $("#gSig").textContent = traducirTexto(GUIA === PASOS_GUIA - 1 ? "Empezar" : "Siguiente");
  document.querySelectorAll("#guia [data-idioma]").forEach(b => b.classList.toggle("on", b.dataset.idioma === IDIOMA));
}
function abrirGuia(i = 0) { GUIA = i; $("#guia").classList.add("on"); pintarGuia(); }
function cerrarGuia() {
  $("#guia").classList.remove("on");
  try { localStorage.setItem("chronify_guia", "1"); } catch (e) {}
}
$("#gSig").onclick = () => { if (GUIA === PASOS_GUIA - 1) return cerrarGuia(); GUIA++; pintarGuia(); };
$("#gAtras").onclick = () => { GUIA = Math.max(0, GUIA - 1); pintarGuia(); };
$("#gSaltar").onclick = ev => { ev.preventDefault(); cerrarGuia(); };
$("#gImportar").onclick = () => { cerrarGuia(); irA("ordenar"); $("#importarArchivo").click(); };
$("#verGuia").onclick = () => abrirGuia(0);
document.querySelectorAll("#guia [data-idioma]").forEach(b => b.onclick = () => {
  if (b.dataset.idioma !== IDIOMA) { try { sessionStorage.setItem("chronify_guia_abierta", "1"); } catch (e) {} cambiarIdioma(b.dataset.idioma); }
});
(() => {  // primera vez en este dispositivo (o vuelve tras cambiar de idioma desde la propia guía)
  let vista = null, seguir = null;
  try { vista = localStorage.getItem("chronify_guia"); seguir = sessionStorage.getItem("chronify_guia_abierta"); sessionStorage.removeItem("chronify_guia_abierta"); } catch (e) {}
  if (!vista || seguir) abrirGuia(0);
})();

// ── novedades tras actualizar: cambios desde la última versión que se abrió en este dispositivo (CHANGELOG) ──
const tuplaVersion = v => String(v).replace(/^v/i, "").split(".").map(x => parseInt(x) || 0);
const masNueva = (a, b) => { const x = tuplaVersion(a), y = tuplaVersion(b); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); return false; };
function textoConNegritas(t) {  // **así** → <b> (sin innerHTML)
  return t.replace(/`/g, "").split("**").map((trozo, i) => i % 2 ? el("b", {}, trozo) : trozo.replace(/\*([^*]+)\*/g, "$1"));
}
function pintarNovedades(lista, actual) {
  $("#nvTitulo").textContent = traducirTexto(`Novedades de la versión ${actual}`);
  $("#nvLista").replaceChildren(...lista.slice(0, 4).flatMap(v => [
    lista.length > 1 ? el("h4", {}, `v${v.version}` + (v.fecha ? ` · ${v.fecha}` : "")) : "",
    v.intro ? el("p", {className:"muted small", style:"margin:0 0 6px"}, v.intro) : "",
    el("ul", {}, ...v.puntos.map(p => el("li", {}, ...textoConNegritas(p))))]));
  $("#novedades").classList.add("on");
}
async function mostrarNovedades() {
  let actual;
  try { actual = (await api("/api/version")).version; } catch (e) { return; }
  let vista = null;
  try { vista = localStorage.getItem("chronify_version"); localStorage.setItem("chronify_version", actual); } catch (e) { return; }
  if (!vista || !masNueva(actual, vista) || $("#guia").classList.contains("on")) return;  // instalación nueva: ya está la guía
  let lista;
  try { lista = await api(`/api/novedades?desde=${encodeURIComponent(vista)}&idioma=${IDIOMA}`); } catch (e) { return; }
  if (lista.length) pintarNovedades(lista, actual);
}
$("#nvCerrar").onclick = () => $("#novedades").classList.remove("on");
$("#verNovedades").onclick = async () => {  // Acerca de: las de esta versión
  try {
    const actual = (await api("/api/version")).version;
    const lista = await api(`/api/novedades?desde=0.0.0&idioma=${IDIOMA}`);  // de la más nueva a la más vieja
    if (lista.length) pintarNovedades(lista.slice(0, 1), actual);
  } catch (e) { toast(e.message); }
};
mostrarNovedades();

// ── sincronizar por Wi-Fi (core/wifi.py): uno recibe (enseña un código), el otro conecta escribiéndolo ──
let W = null, WIFI_VIGILAR = false, WIFI_DIR = false, MULTICAST = false;
async function pintarWifi() {
  let w;
  try { w = W = await api("/api/wifi"); } catch (e) { return; }
  if (w.web) return;
  if (window.ChronifyAndroid && window.ChronifyAndroid.multicast && MULTICAST !== !!w.esperando) {
    MULTICAST = !!w.esperando;  // para oír al otro cuando busca este móvil en la red
    try { window.ChronifyAndroid.multicast(MULTICAST); } catch (e) {}
  }
  if (w.resultado) RESULTADO.wifi = {recibido: w.resultado.aqui, enviado: w.resultado.alli, t: w.resultado.t};
  if (w.resultado && w.resultado.direccion) { try { localStorage.setItem("chronify_wifi_dir", w.resultado.direccion); } catch (e) {} }
  // recibiendo: lo que hay que escribir en el otro, en grande
  $("#wfRecibiendo").replaceChildren(w.esperando ? el("div", {className:"recibiendo"},
    el("div", {}, "En el otro dispositivo pulsa Conectar a otro y escribe:"),
    el("div", {className:"row", style:"margin-top:6px"}, el("span", {className:"muted"}, "Código"), el("span", {className:"codigo"}, w.codigo)),
    el("div", {className:"muted small", style:"margin-top:4px"}, el("span", {}, `Dirección ${w.direccion} (solo si hace falta)`), " · ",
      el("span", {}, `quedan ${w.quedan} s`)),
    el("button", {style:"margin-top:10px", onclick: async () => { await api("/api/wifi/parar", {}).catch(() => {}); pintarWifi(); }}, "Cancelar")) : "");
  document.querySelectorAll(".wfRecibir").forEach(b => { b.disabled = w.conectando; b.style.display = w.esperando ? "none" : ""; });
  $("#wfConectar").disabled = w.conectando || w.esperando;
  if (w.pedir_direccion && !WIFI_DIR) verDireccion();
  $("#wfEstado").replaceChildren(
    w.conectando ? el("span", {className:"tag info"}, "Sincronizando…") : "",
    w.log.length && (w.conectando || w.error) ? el("pre", {className:"muted small", style:"white-space:pre-wrap;margin:6px 0 0"}, w.log.join("\n")) : "",
    w.error ? el("div", {className: w.pedir_direccion ? "aviso" : "error"}, w.error) : "");
  pintarResultado();
  const vivo = w.esperando || w.conectando;
  if (vivo) { WIFI_VIGILAR = true; setTimeout(pintarWifi, 1000); }
  else if (WIFI_VIGILAR) { WIFI_VIGILAR = false; if (w.resultado) { cargar(); toast(traducirTexto("Sincronizado por Wi-Fi")); } }
}
function verDireccion() {  // no se encontró el otro en la red (o se prefiere escribirla): campo de dirección
  WIFI_DIR = true;
  $("#wfDir").style.display = "";
  $("#wfDirVer").style.display = "none";
  try { if (!$("#wfDir").value) $("#wfDir").value = localStorage.getItem("chronify_wifi_dir") || ""; } catch (e) {}
}
$("#wfDirVer").onclick = ev => { ev.preventDefault(); verDireccion(); $("#wfDir").focus(); };
document.querySelectorAll(".wfRecibir").forEach(b => b.onclick = async () => {
  try { await api("/api/wifi/esperar", {}); } catch (e) { toast(e.message); }
  pintarWifi();
});
$("#wfConectar").onclick = async () => {
  const direccion = WIFI_DIR ? $("#wfDir").value.trim() : "", codigo = $("#wfCodigo").value.trim();
  if (direccion) { try { localStorage.setItem("chronify_wifi_dir", direccion); } catch (e) {} }
  try { await api("/api/wifi/conectar", {direccion, codigo}); $("#wfCodigo").value = ""; } catch (e) { toast(e.message); }
  pintarWifi();
};
$("#wfCodigo").addEventListener("keydown", ev => { if (ev.key === "Enter") $("#wfConectar").click(); });
pintarModoSinc();
