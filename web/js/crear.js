// Pestaña Crear lista: canciones de las listas que elijas, por géneros (familias que se despliegan en subgéneros, tus
// listas de género) y/o años, sin duplicados y por fecha real. Resultado: lista en Spotify (API) o txt para pegar.
// Lo que se puede elegir sale de las canciones de quien usa la app (core/crear.py), nunca de una lista fija.
const CR = {op: null, fuentes: null, familias: new Set(), subgeneros: new Set(), listas: new Set(), desde: "", hasta: "",
            abiertas: new Set(), busca: "", nombreTocado: false, ultimo: null, t: null};

const dato = n => { n.dataset.sinTraducir = ""; return n; };  // nombres de listas, géneros y canciones: no se traducen
const filtroCrear = () => ({fuentes: CR.fuentes, familias: [...CR.familias], subgeneros: [...CR.subgeneros],
  listas: [...CR.listas], desde: CR.desde || null, hasta: CR.hasta || null});

async function cargarCrear() {
  try { CR.op = await api("/api/crear/opciones", {fuentes: CR.fuentes, idioma: IDIOMA}); }
  catch (e) { $("#crearGeneros").replaceChildren(el("div", {className: "error small"}, e.message)); return; }
  if (!CR.fuentes) CR.fuentes = CR.op.fuentes.filter(f => f.marcada).map(f => f.nombre);
  pintarCrear();
  filtrarCrear();
}

const chip = (texto, n, marcada, onchange, extra = {}) => el("label", {className: "chip" + (marcada ? " on" : "") + (extra.disabled ? " off" : ""), title: extra.title || ""},
  el("input", {type: "checkbox", checked: marcada, disabled: !!extra.disabled, onchange: ev => onchange(ev.target.checked)}),
  (extra.dato ? dato : x => x)(el("span", {}, texto)), n != null ? el("span", {className: "muted"}, " " + n.toLocaleString(LOCALE)) : "");

function pintarCrear() {
  const op = CR.op;
  if (!op.total) {
    $("#crearFuentes").replaceChildren(el("div", {className: "muted"}, "Primero carga tus listas en Resumen."));
    ["#crearGeneros", "#crearAnios", "#crearResultado"].forEach(s => $(s).replaceChildren());
    return;
  }
  // 1. de qué listas salen las canciones
  const cambiarFuentes = nuevas => { CR.fuentes = nuevas; cargarCrear(); };
  $("#crearFuentes").replaceChildren(
    el("div", {className: "row"}, el("b", {}, "Canciones de"),
      el("button", {className: "mini", onclick: () => cambiarFuentes(op.fuentes.map(f => f.nombre))}, "todas"),
      el("button", {className: "mini", onclick: () => cambiarFuentes(op.fuentes.filter(f => !f.solo_lectura).map(f => f.nombre))}, "todas menos las que te gustan"),
      el("span", {className: "muted small"}, `${op.total.toLocaleString(LOCALE)} canciones distintas`)),
    el("div", {className: "chips"}, ...op.fuentes.map(f => chip(f.nombre === "Liked_Songs" ? "Canciones que te gustan" : f.nombre, f.n,
      CR.fuentes.includes(f.nombre), on => cambiarFuentes(on ? [...CR.fuentes, f.nombre] : CR.fuentes.filter(x => x !== f.nombre)),
      {dato: f.nombre !== "Liked_Songs"}))));
  // 2. géneros: familias que se despliegan, buscador y tus listas de género
  const busca = CR.busca.trim().toLowerCase();
  const filas = op.familias.map(f => {
    const subs = busca ? f.subgeneros.filter(s => s.nombre.toLowerCase().includes(busca)) : f.subgeneros;
    if (busca && !subs.length && !f.nombre.toLowerCase().includes(busca)) return null;
    const abierta = CR.abiertas.has(f.clave) || (busca && subs.length);
    const entera = CR.familias.has(f.clave), marcadas = f.subgeneros.filter(s => CR.subgeneros.has(s.nombre)).length;
    return el("div", {className: "familia"},
      el("div", {className: "row"},
        el("button", {className: "mini plegar", title: abierta ? "Ocultar subgéneros" : "Ver subgéneros",
          onclick: () => { CR.abiertas[abierta ? "delete" : "add"](f.clave); pintarCrear(); }}, abierta ? "▾" : "▸"),
        chip(f.nombre, f.n, entera, on => { CR.familias[on ? "add" : "delete"](f.clave); cambioCrear(); }),
        !entera && marcadas ? el("span", {className: "tag info"}, marcadas === 1 ? "1 subgénero" : `${marcadas} subgéneros`) : "",
        f.deducidas ? el("span", {className: "muted small", title: "Canciones sin género de Spotify que están en tus listas de género de este estilo"},
          `${f.deducidas} sin género, deducidas de tus listas`) : ""),
      abierta ? el("div", {className: "chips subgeneros"}, ...subs.map(s => chip(s.nombre, s.n, entera || CR.subgeneros.has(s.nombre),
        on => { CR.subgeneros[on ? "add" : "delete"](s.nombre); cambioCrear(); },
        {dato: true, disabled: entera, title: entera ? "Ya va incluido: tienes marcada la familia entera" : ""}))) : "");
  }).filter(Boolean);
  const nGen = CR.familias.size + CR.subgeneros.size + CR.listas.size;
  $("#crearGeneros").replaceChildren(
    el("div", {className: "row"}, el("b", {}, "Géneros"),
      el("input", {type: "search", placeholder: "Buscar un género…", value: CR.busca, oninput: ev => { CR.busca = ev.target.value; pintarCrear();
        const i = $("#crearGeneros input[type=search]"); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }}),
      nGen ? el("button", {className: "mini", onclick: () => { CR.familias.clear(); CR.subgeneros.clear(); CR.listas.clear(); cambioCrear(); }}, "quitar géneros") : "",
      el("span", {className: "muted small"}, nGen ? "Entra la canción que tenga cualquiera de los marcados." : "Sin marcar ninguno entran todos los géneros.")),
    ...filas,
    !filas.length ? el("div", {className: "muted small"}, "Ningún género contiene eso.") : "",
    op.listas_genero.length ? el("div", {style: "margin-top:12px"},
      el("div", {className: "muted small"}, "Tus listas de género (Ajustes → Tus listas): todas sus canciones, tengan o no género de Spotify"),
      el("div", {className: "chips"}, ...op.listas_genero.map(l => chip(l.nombre, l.n, CR.listas.has(l.nombre),
        on => { CR.listas[on ? "add" : "delete"](l.nombre); cambioCrear(); },
        {dato: true, title: l.familias.length ? "Sus canciones sin género cuentan como: " + l.familias.join(", ") : ""})))) : "",
    op.sin_genero ? el("div", {className: "muted small", style: "margin-top:8px"},
      `${op.sin_genero} canciones no tienen género de Spotify ni están en una de tus listas de género: solo salen si no marcas ningún género.`) : "");
  // 3. años
  const a = op.anios;
  const anio = (clave, ph) => el("input", {type: "number", min: a.min || 1900, max: a.max || 2100, placeholder: ph, value: CR[clave], style: "width:90px",
    onchange: ev => { CR[clave] = ev.target.value; cambioCrear(); }});
  $("#crearAnios").replaceChildren(
    el("div", {className: "row"}, el("b", {}, "Años"), "desde", anio("desde", a.min || ""), "hasta", anio("hasta", a.max || ""),
      CR.desde || CR.hasta ? el("button", {className: "mini", onclick: () => { CR.desde = CR.hasta = ""; cambioCrear(); }}, "todos los años") : "",
      el("span", {className: "muted small"}, "Por la fecha real de cada canción. Toca una década; toca otra para ampliar el rango.")),
    el("div", {className: "chips"}, ...a.decadas.map(d => {
      const dentro = CR.desde && CR.hasta && +CR.desde <= d.d && +CR.hasta >= d.d + 9;
      return el("button", {className: "chip" + (dentro ? " on" : ""), onclick: () => {
        if (dentro && +CR.desde === d.d && +CR.hasta === d.d + 9) { CR.desde = CR.hasta = ""; }
        else if (CR.desde && CR.hasta && !dentro && (d.d === +CR.hasta + 1 || d.d + 9 === +CR.desde - 1 || d.d > +CR.hasta || d.d + 9 < +CR.desde)) {
          CR.desde = String(Math.min(+CR.desde, d.d)); CR.hasta = String(Math.max(+CR.hasta, d.d + 9));
        } else { CR.desde = String(d.d); CR.hasta = String(d.d + 9); }
        cambioCrear(); }}, `${d.d}s`, el("span", {className: "muted"}, " " + d.n.toLocaleString(LOCALE)));
    })));
  pintarGuardadas();
}

function cambioCrear() { pintarCrear(); clearTimeout(CR.t); CR.t = setTimeout(filtrarCrear, 150); }

async function filtrarCrear() {
  let r;
  try { r = await api("/api/crear/filtrar", {filtro: filtroCrear(), idioma: IDIOMA}); }
  catch (e) { $("#crearResultado").replaceChildren(el("div", {className: "error small"}, e.message)); return; }
  CR.ultimo = r;
  if (!CR.nombreTocado) CR.nombre = r.nombre;
  let sp = null;
  try { sp = await api("/api/spotify"); } catch (e) { /* sin Spotify: solo txt */ }
  const conectado = sp && sp.conectado && !sp.bloqueado && !(sp.cuenta && sp.cuenta.error);
  const nombre = dato(el("input", {value: CR.nombre, maxLength: 100, style: "min-width:240px;flex:1",
    oninput: ev => { CR.nombre = ev.target.value; CR.nombreTocado = true; }}));
  const yaGuardada = CR.op.guardadas.some(g => g.nombre === CR.nombre.trim());
  $("#crearResultado").replaceChildren(
    el("div", {className: "row"}, el("b", {style: "font-size:18px"}, `${r.n.toLocaleString(LOCALE)} canciones`),
      el("span", {className: "muted small"}, "sin duplicados (ni la misma canción en dos copias), ordenadas por fecha real")),
    r.n ? el("div", {className: "row", style: "margin-top:10px"}, el("span", {}, "Nombre"), nombre)
      : el("div", {className: "muted small", style: "margin-top:6px"}, "Ninguna canción cumple todo lo elegido: quita algún género, amplía los años o marca más listas."),
    r.n ? el("div", {className: "row", style: "margin-top:10px"},
      conectado ? el("button", {className: "pri", disabled: sp.activo, onclick: crearEnSpotify,
        title: "Crea una lista privada en tu cuenta (si ya la creaste con este nombre, la actualiza)"}, "Crear en Spotify") : "",
      E && E.android ? "" : el("button", {onclick: async () => { await navigator.clipboard.writeText(await api("/api/crear/txt", {filtro: filtroCrear()})); toast(`Copiadas ${r.n} canciones`); }}, "copiar txt"),
      E && E.android ? "" : el("button", {onclick: async () => {
        const t = await api("/api/crear/txt", {filtro: filtroCrear()});
        const a = el("a", {href: URL.createObjectURL(new Blob([t], {type: "text/plain"})), download: (CR.nombre.trim() || "lista") + ".txt"});
        document.body.append(a); a.click(); a.remove(); }}, "descargar txt"),
      el("button", {title: "Guarda lo elegido para volver a crearla más adelante con las canciones nuevas", onclick: async () => {
        try { CR.op.guardadas = (await api("/api/crear/guardar", {nombre: CR.nombre, filtro: filtroCrear()})).guardadas; pintarGuardadas(); toast("Guardada"); }
        catch (e) { toast(e.message); } }}, yaGuardada ? "guardar cambios" : "guardar para luego")) : "",
    r.n && !conectado ? el("div", {className: "muted small", style: "margin-top:8px"}, sp && sp.conectado
      ? "Ahora Spotify no deja usar su API (mira Ajustes): crea en Spotify una lista vacía y pega el txt (Ctrl+V)."
      : E && E.android ? "En el móvil no se puede pegar en Spotify: pulsa «guardar para luego» y sincroniza con el PC (Ajustes). Allí la tendrás en Tus listas guardadas para copiar el txt."
      : "Sin Spotify conectado: crea en Spotify una lista vacía, pega el txt (Ctrl+V) y listo. Con Spotify conectado (Ajustes) se crea sola.") : "",
    el("div", {id: "crearLog"}),
    r.n ? el("details", {style: "margin-top:10px"}, el("summary", {}, r.n > r.muestra.length ? `Ver las primeras ${r.muestra.length}` : "Ver las canciones"),
      el("table", {}, el("tbody", {}, ...r.muestra.map(p => el("tr", {}, el("td", {className: "muted small"}, p.fecha || "?"),
        dato(el("td", {}, p.t)), el("td", {}, link(p.id))))))) : "");
}

async function crearEnSpotify() {
  const nombre = CR.nombre.trim();
  if (!nombre) return toast("Ponle un nombre a la lista");
  if (!confirm(`¿Crear en Spotify la lista privada "${nombre}" con ${CR.ultimo.n} canciones?\n\nSi ya creaste una con este nombre desde aquí, se sustituye su contenido. Se guarda para poder actualizarla más adelante.`)) return;
  try { await api("/api/spotify/crear_filtro", {nombre, filtro: filtroCrear(), idioma: IDIOMA}); } catch (e) { return toast(e.message); }
  vigilarCrear();
}

async function vigilarCrear() {
  const s = await api("/api/spotify").catch(() => null);
  if (!s) return;
  const caja = $("#crearLog");
  if (caja) caja.replaceChildren(
    s.activo ? el("span", {className: "tag info"}, "Creando la lista…") : "",
    s.error ? el("div", {className: "error small", style: "margin-top:8px"}, "Spotify: " + s.error) : "",
    s.log.length ? el("pre", {className: "muted small", style: "white-space:pre-wrap;margin:8px 0 0"}, s.log.join("\n")) : "");
  if (s.activo) return setTimeout(vigilarCrear, 1000);
  CR.op.guardadas = (await api("/api/crear/opciones", {fuentes: CR.fuentes, idioma: IDIOMA})).guardadas;
  pintarGuardadas();
}

function pintarGuardadas() {
  const g = (CR.op && CR.op.guardadas) || [];
  $("#crearGuardadas").style.display = g.length ? "" : "none";
  $("#crearGuardadas").replaceChildren(el("b", {}, "Tus listas guardadas"),
    el("div", {className: "muted small"}, "Vuelve a crearlas cuando añadas canciones: entran las nuevas que cumplan lo elegido. Se pasan entre el PC y el móvil al sincronizar."),
    el("table", {}, el("tbody", {}, ...g.map(x => el("tr", {},
      dato(el("td", {}, x.nombre)), el("td", {className: "muted small"}, x.en_spotify ? "en Spotify" : "solo guardada"),
      el("td", {className: "row"},
        el("button", {className: "mini", title: "Pone aquí arriba lo que elegiste", onclick: () => {
          const f = x.filtro || {};
          CR.fuentes = f.fuentes || null; CR.familias = new Set(f.familias || []); CR.subgeneros = new Set(f.subgeneros || []);
          CR.listas = new Set(f.listas || []); CR.desde = f.desde || ""; CR.hasta = f.hasta || "";
          CR.nombre = x.nombre; CR.nombreTocado = true; cargarCrear(); scrollTo({top: 0}); }}, "abrir"),
        E && E.android ? "" : el("button", {className: "mini", title: "Copia el txt con las canciones de ahora para pegarlo en Spotify", onclick: async () => {
          const t = await api("/api/crear/txt", {filtro: x.filtro || {}});
          await navigator.clipboard.writeText(t); toast(`Copiadas ${t.trim() ? t.trim().split("\n").length : 0} canciones`); }}, "copiar txt"),
        el("button", {className: "mini", onclick: async () => {
          if (!confirm(`¿Olvidar "${x.nombre}"? La lista de Spotify, si la creaste, no se borra.`)) return;
          CR.op.guardadas = (await api("/api/crear/borrar", {nombre: x.nombre})).guardadas; pintarGuardadas(); }}, "olvidar")))))));
}
