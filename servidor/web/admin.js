// La página de administración del servidor. Sin nada de fuera: habla solo con el servidor que la ha dado.
// Todo lo que llega se pone como texto (textContent), nunca como HTML: un jugador puede llamarse como quiera.
"use strict";

const $ = (id) => document.getElementById(id);
const NIVELES = ["ver", "moderar", "todo"];
let textos = {}, sesion = null, foto = null, desde = 0, cuentas = [], invitaciones = [], lineas = [], ultimoCuentas = "";
let secciones = [], cambios = new Map(), errores = {}, reloj = null, finSesion = 0, avisado = false, sinRed = false, pidiendo = false;

/** Un texto del servidor con sus huecos rellenos: T("kb", {n: 3}). */
function T(clave, huecos = {}) {
  return (textos[clave] ?? clave).replace(/\{(\w+)\}/g, (todo, h) => (h in huecos ? String(huecos[h]) : todo));
}
const puede = (nivel) => sesion !== null && NIVELES.indexOf(sesion.permiso) >= NIVELES.indexOf(nivel);

/** Un elemento con sus propiedades y lo que lleva dentro. */
function el(nombre, propiedades = {}, ...dentro) {
  const e = document.createElement(nombre);
  for (const [k, v] of Object.entries(propiedades)) {
    if (v === null || v === false || v === undefined) continue;
    if (k === "clic") e.addEventListener("click", v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...dentro);
  return e;
}
function poner(e, texto) { if (e.textContent !== texto) e.textContent = texto; }

/** Dice algo en la región viva. Se vacía antes, para que dos avisos iguales seguidos se digan los dos. */
function decir(texto, mal = false) {
  const donde = $(mal ? "fallo" : "dicho");
  $("dicho").textContent = $("fallo").textContent = "";
  setTimeout(() => { donde.textContent = texto; }, 60);
}

// ------------------------------------------------------------------ hablar con el servidor
class Fallo extends Error {
  constructor(codigo, texto) { super(texto); this.codigo = codigo; }
}
async function pedir(camino, cuerpo) {
  const cabeceras = cuerpo ? { "Content-Type": "application/json" } : {};
  if (cuerpo && sesion) cabeceras["X-CSRF"] = sesion.csrf;
  let r, d;
  try {
    r = await fetch(camino, { method: cuerpo ? "POST" : "GET", headers: cabeceras, body: cuerpo ? JSON.stringify(cuerpo) : undefined, credentials: "same-origin", cache: "no-store", redirect: "error" });
    d = await r.json();
  } catch (e) {
    throw new Fallo("red", T("sin_red"));
  }
  if (sinRed) { sinRed = false; decir(T("con_red")); }
  if (!d.ok) {
    if (r.status === 401 && d.codigo !== "clave") fuera(d.texto);
    throw new Fallo(d.codigo, d.texto);
  }
  if (typeof d.queda === "number") finSesion = Date.now() + d.queda * 1000;
  return d;
}
const accion = (nombre, datos = {}, sola = false) => pedir("/api/accion", { accion: nombre, datos, sola });

/** Hace una acción pedida por la persona, dice cómo ha ido y pone al día lo que se ve. */
async function hacer(nombre, datos = {}) {
  try {
    const r = await accion(nombre, datos);
    decir(r.texto || T("hecho"));
    await refrescar(true);
    return r;
  } catch (e) {
    if (!(e instanceof Fallo)) throw e;
    if (sesion) decir(e.message, true);
    return null;
  }
}

// ------------------------------------------------------------------ preguntar
let cerrarPregunta = () => {};
/** Pregunta en un diálogo. campos: [{id, etiqueta, tipo, maximo, valor, obligado, ayuda}]. Devuelve lo escrito, o null si se cancela. */
function preguntar({ titulo, texto, campos = [], si, peligro = false }) {
  const dialogo = $("pregunta"), zona = $("p-campos"), volver = document.activeElement;
  poner($("p-titulo"), titulo);
  poner($("p-texto"), texto);
  poner($("p-si"), si);
  $("p-si").classList.toggle("peligro", peligro);
  $("p-error").textContent = "";
  zona.replaceChildren(...campos.map((c) => {
    const id = "pc-" + c.id;          // con su propio prefijo: «texto» y «titulo» ya son del diálogo
    const control = el("input", { id, type: c.tipo || "text", maxlength: c.maximo, min: c.min, max: c.max, autocomplete: "off", required: c.obligado, "aria-describedby": c.ayuda ? id + "-ayuda" : null });
    if (c.tipo === "checkbox") return el("div", { class: "campo casilla" }, control, el("label", { for: id }, c.etiqueta));
    control.value = c.valor ?? "";
    return el("div", { class: "campo" }, el("label", { for: id }, c.etiqueta), control, ...(c.ayuda ? [el("p", { class: "ayuda", id: id + "-ayuda" }, c.ayuda)] : []));
  }));
  return new Promise((resolver) => {
    let acabado = false;
    // Se recoge todo aquí, y no al llegar «close», que el navegador puede dar tarde: otra pregunta podría estar ya abierta.
    const acabar = (hecho) => {
      if (acabado) return;
      acabado = true;
      $("f-pregunta").removeEventListener("submit", enviar);
      $("p-no").removeEventListener("click", cancelar);
      dialogo.removeEventListener("cancel", escape);
      zona.replaceChildren();
      if (dialogo.open) dialogo.close();
      if (volver && volver.isConnected) volver.focus();
      cerrarPregunta = () => {};
      resolver(hecho);
    };
    const enviar = (ev) => {
      ev.preventDefault();
      const r = {};
      for (const c of campos) {
        const control = $("pc-" + c.id);
        control.removeAttribute("aria-invalid");
        if (!control.checkValidity()) {
          $("p-error").textContent = c.obligado && !control.value ? T("falta", { campo: c.etiqueta }) : T("no_vale", { campo: c.etiqueta });
          control.setAttribute("aria-invalid", "true");
          control.focus();
          return;
        }
        r[c.id] = c.tipo === "checkbox" ? control.checked : control.value.trim();
      }
      acabar(r);
    };
    const cancelar = () => acabar(null);
    const escape = (ev) => { ev.preventDefault(); acabar(null); };
    cerrarPregunta = cancelar;
    $("f-pregunta").addEventListener("submit", enviar);
    $("p-no").addEventListener("click", cancelar);
    dialogo.addEventListener("cancel", escape);
    dialogo.showModal();
    (campos.length ? $("pc-" + campos[0].id) : $("p-no")).focus();
  });
}

// ------------------------------------------------------------------ tablas y listas que no pierden el foco
/** Pone al día una tabla: toca solo lo que ha cambiado, así el foco y el cursor del lector se quedan donde están. */
function tabla(id, filas, clave, columnas, botones = null) {
  const cuerpo = $(id).tBodies[0], hay = new Map(Array.from(cuerpo.rows, (r) => [r.dataset.clave, r]));
  const enfocada = document.activeElement && document.activeElement.closest(`#${id} tbody tr`);
  let anterior = null;
  for (const f of filas) {
    const k = String(clave(f));
    let fila = hay.get(k);
    if (!fila) {
      fila = el("tr", { "data-clave": k }, ...columnas.map((_, n) => (n ? el("td") : el("th", { scope: "row" }))));
      if (botones) fila.append(el("td", { "data-nivel": "moderar" }));
    }
    hay.delete(k);
    fila.dato = f;
    columnas.forEach((c, n) => poner(fila.cells[n], String(c(f))));
    if (botones) {
      const lista = botones(f).filter((b) => puede(b.nivel || "moderar")), celda = fila.cells[columnas.length], sello = lista.map((b) => b.texto).join("|") + "|" + columnas[0](f);
      celda.hidden = !puede("moderar");
      if (celda.dataset.sello !== sello) {
        const tenia = Array.prototype.indexOf.call(celda.children, document.activeElement);
        celda.replaceChildren(...lista.map((b) => el("button", { type: "button", class: b.peligro ? "peligro" : null, clic: () => b.hacer(fila.dato) }, b.texto, el("span", { class: "oculto" }, ": " + columnas[0](f)))));
        celda.dataset.sello = sello;
        if (tenia >= 0 && celda.lastChild) (celda.children[tenia] || celda.lastChild).focus();
      }
    }
    const donde = anterior ? anterior.nextElementSibling : cuerpo.firstElementChild;
    if (donde !== fila) cuerpo.insertBefore(fila, donde);
    anterior = fila;
  }
  let perdida = false;
  for (const fila of hay.values()) { perdida = perdida || fila === enfocada; fila.remove(); }
  $(id).parentElement.hidden = filas.length === 0;
  if (perdida) $(id).closest("section").querySelector("h2").focus();
}
function lista(e, textosDe) {
  textosDe.forEach((t, n) => { if (e.children[n]) poner(e.children[n], t); else e.append(el("li", {}, t)); });
  while (e.children.length > textosDe.length) e.lastElementChild.remove();
}
function definiciones(e, pares) {
  pares.forEach(([k, v], n) => {
    if (!e.children[2 * n]) e.append(el("dt"), el("dd"));
    poner(e.children[2 * n], k);
    poner(e.children[2 * n + 1], v);
  });
  while (e.children.length > 2 * pares.length) e.lastElementChild.remove();
}

// ------------------------------------------------------------------ lo que se ve
function cuanto(segundos) {
  const m = Math.floor(segundos / 60), h = Math.floor(m / 60), d = Math.floor(h / 24);
  return d ? T("dias", { d, h: h % 24 }) : h ? T("horas", { h, m: m % 60 }) : T("n_minutos", { m });
}
const fecha = (t) => new Date(t * 1000).toLocaleString(document.documentElement.lang);
const sino = (v) => T(v ? "si" : "no");

function verEstado() {
  const f = foto;
  definiciones($("l-estado"), [
    [T("d_nombre"), f.nombre],
    [T("d_marcha"), f.parando ? T("parando") : cuanto(f.ahora - f.inicio)],
    [T("d_jugadores"), f.max_jugadores > 0 ? T("de_tantos", { n: f.jugadores.length, tope: f.max_jugadores }) : T("sin_limite", { n: f.jugadores.length })],
    [T("d_personajes"), String(f.personajes)],
    [T("d_puerto"), String(f.puerto)],
    [T("d_cifrado"), f.cifrado ? T("cifrado_si") : T("cifrado_no")],
    [T("d_huella"), f.huella_cert || T("ninguna")],
    [T("d_mundo"), T("mundo", { v: f.mundo_version, n: f.localidades })],
    [T("d_entrada"), T("entrada_" + f.entrada)],
  ]);
  poner($("titular"), T("titulo_de", { nombre: f.nombre }));
  poner($("v-jugadores"), f.jugadores.length ? "" : T("nadie"));
  $("v-jugadores").hidden = f.jugadores.length > 0;
  tabla("t-jugadores", f.jugadores, (g) => g.cuenta, [
    (g) => g.nombre, (g) => g.mapa || T("sin_situar"), (g) => sino(g.admin), (g) => (g.juego || "") + (g.mismo_mundo ? "" : ", " + T("otra_version")) + (g.ip ? ", " + g.ip : ""),
  ], (g) => [
    { texto: T("b_mensaje_a"), hacer: mensajeA }, { texto: T("b_expulsar"), hacer: expulsar },
    { texto: T("b_vetar"), hacer: vetar, peligro: true },
  ]);
  document.title = tituloPagina();
}
function verCuentas() {
  const busca = $("buscar-cuenta").value.trim().toLowerCase(), hay = cuentas.filter((c) => c.nombre.toLowerCase().includes(busca));
  poner($("v-cuentas"), cuentas.length && !hay.length ? T("ninguna_cuenta") : T("sin_cuentas"));
  $("v-cuentas").hidden = hay.length > 0;
  tabla("t-cuentas", hay, (c) => c.id, [
    (c) => c.nombre,
    (c) => [c.dentro && T("dentro"), c.admin && T("es_admin"), c.vetado && T("vetada")].filter(Boolean).join(", ") || T("normal"),
    (c) => (c.visto ? fecha(c.visto) : T("nunca")), (c) => c.juego,
  ], (c) => [
    c.vetado ? { texto: T("b_perdonar"), hacer: (x) => hacer("perdonar", { cuenta: x.id }) } : { texto: T("b_vetar"), hacer: vetar, peligro: true },
    { texto: T("b_renombrar"), hacer: renombrar },
    { texto: T(c.admin ? "b_no_admin" : "b_admin"), nivel: "todo", hacer: administrador },
    { texto: T("b_borrar"), nivel: "todo", hacer: borrarCuenta, peligro: true },
  ]);
  $("v-invitaciones").hidden = invitaciones.length > 0;
  tabla("t-invitaciones", invitaciones, (i) => i.codigo, [(i) => i.codigo, (i) => (i.usada ? T("usada_por", { nombre: i.por || "?" }) : T("libre"))],
    (i) => (i.usada ? [] : [{ texto: T("b_anular"), hacer: (x) => hacer("anular_invitacion", { codigo: x.codigo }) }]));
}
async function traerCuentas(sola) {
  const d = (await accion("listas", {}, sola)).datos;
  cuentas = d.cuentas;
  invitaciones = d.invitaciones;
  verCuentas();
}
async function traerCalle(sola) {
  const d = (await accion("calle", {}, sola)).datos;
  lista($("l-calle"), d.estado.split("\n"));
  tabla("t-sucesos", d.sucesos, (s) => s.id, [(s) => s.nombre, (s) => s.minutos], () => [{ texto: T("b_lanzar"), hacer: lanzar }, { texto: T("b_programar"), hacer: programar }]);
  $("v-notas").hidden = d.notas.length > 0;
  tabla("t-notas", d.notas, (n) => n.id, [(n) => n.nombre, (n) => n.lugar, (n) => n.texto, (n) => n.valor], () => [{ texto: T("b_borrar"), peligro: true, hacer: (n) => hacer("nota_borrar", { nota: n.id }) }]);
  tabla("t-productos", d.productos, (p) => p.id, [(p) => p.nombre, (p) => p.pct + " %", (p) => p.ventas], () => [{ texto: T("b_precio"), hacer: precio }]);
}
async function traerCopias() {
  const d = (await accion("copias", {}, true)).datos;
  $("v-copias").hidden = d.length > 0;
  tabla("t-copias", d, (c) => c.nombre, [(c) => c.nombre, (c) => fecha(c.momento) + (c.automatica ? ", " + T("automatica") : ""), (c) => T("kb", { n: Math.max(1, Math.round(c.bytes / 1024)) })],
    () => [{ texto: T("b_restaurar"), nivel: "todo", hacer: restaurar, peligro: true }]);
}
async function traerAuditoria() {
  const d = (await accion("auditoria", {}, true)).datos;
  tabla("t-auditoria", d.map((a, n) => ({ ...a, n })), (a) => a.n, [(a) => a.cuando, (a) => a.quien, (a) => a.que, (a) => a.resto]);
}

/** Pone al día el estado, los jugadores y el registro; y lo que haga falta del apartado en el que se está. */
async function refrescar(sola = false) {
  if (pidiendo || !sesion) return;
  pidiendo = true;
  try {
    const f = (await accion("estado", { registro_desde: desde }, sola)).datos;
    if (f.registro_n < desde) lineas = [];
    desde = f.registro_n;
    if (f.registro.length) {
      lineas = f.registro.slice().reverse().concat(lineas).slice(0, 500);
      if (apartado() === "registro") lista($("l-registro"), lineas);
    }
    foto = f;
    verEstado();
    const sello = f.jugadores.map((g) => g.cuenta).join();
    if (["cuentas", "invitaciones"].includes(apartado()) || sello !== ultimoCuentas) { ultimoCuentas = sello; await traerCuentas(true); }
    if (apartado() === "calle") await traerCalle(true);
  } catch (e) {
    if (!(e instanceof Fallo)) throw e;
    if (e.codigo === "red" && !sinRed) { sinRed = true; decir(e.message, true); } else if (e.codigo !== "red" && sesion) decir(e.message, true);
  } finally {
    pidiendo = false;
  }
}

// ------------------------------------------------------------------ lo que se hace
const ACCIONES = {
  async aviso() {
    const r = await preguntar({ titulo: T("b_aviso"), texto: T("aviso_texto"), si: T("b_decir"), campos: [{ id: "texto", etiqueta: T("texto"), maximo: 300, obligado: true }] });
    if (r) await hacer("aviso", r);
  },
  async mensaje_dia() {
    const r = await preguntar({ titulo: T("b_mensaje"), texto: T("mensaje_texto"), si: T("b_cambiar"), campos: [{ id: "texto", etiqueta: T("texto"), maximo: 300, valor: foto.mensaje_dia }] });
    if (r) await hacer("mensaje_dia", r);
  },
  guardar: () => hacer("guardar"),
  invitar: () => hacer("invitar"),
  boletin: () => hacer("boletin"),
  async copia() { if (await hacer("copia")) await traerCopias(); },
  async suceso_terminar() { if (await preguntar({ titulo: T("b_terminar"), texto: T("terminar_texto"), si: T("b_terminar") })) await hacer("suceso_terminar"); },
  async notas_borrar() { if (await preguntar({ titulo: T("b_notas"), texto: T("notas_texto"), si: T("b_notas"), peligro: true })) await hacer("notas_borrar"); },
  async reiniciar() {
    const r = await preguntar({ titulo: T("b_reiniciar"), texto: T("reiniciar_texto"), si: T("b_reiniciar"), campos: [{ id: "aviso", etiqueta: T("segundos"), tipo: "number", min: 0, max: 600, ayuda: T("segundos_ayuda") }] });
    if (r) await hacer("reiniciar", r.aviso === "" ? {} : { aviso: Number(r.aviso) });
  },
  async apagar() { if (await preguntar({ titulo: T("b_apagar"), texto: T("apagar_texto"), si: T("b_apagar"), peligro: true })) await hacer("apagar"); },
};
async function mensajeA(g) {
  const r = await preguntar({ titulo: T("mensaje_para", { nombre: g.nombre }), texto: T("mensaje_a_texto"), si: T("b_decir"), campos: [{ id: "texto", etiqueta: T("texto"), maximo: 300, obligado: true }] });
  if (r) await hacer("decir", { cuenta: g.cuenta, texto: r.texto });
}
async function expulsar(g) {
  const r = await preguntar({ titulo: T("expulsar_a", { nombre: g.nombre }), texto: T("expulsar_texto"), si: T("b_expulsar"), campos: [{ id: "motivo", etiqueta: T("motivo"), maximo: 200 }] });
  if (r) await hacer("expulsar", { cuenta: g.cuenta, motivo: r.motivo });
}
async function vetar(g) {
  const r = await preguntar({ titulo: T("vetar_a", { nombre: g.nombre }), texto: T("vetar_texto"), si: T("b_vetar"), peligro: true, campos: [{ id: "motivo", etiqueta: T("motivo"), maximo: 200 }] });
  if (r) await hacer("vetar", { cuenta: g.cuenta ?? g.id, motivo: r.motivo });
}
async function renombrar(c) {
  const r = await preguntar({ titulo: T("renombrar_a", { nombre: c.nombre }), texto: T("renombrar_texto"), si: T("b_renombrar"), campos: [{ id: "nuevo", etiqueta: T("nombre_nuevo"), maximo: 24, valor: c.nombre, obligado: true }] });
  if (r) await hacer("renombrar", { cuenta: c.id, nuevo: r.nuevo });
}
async function administrador(c) {
  const poner = !c.admin, clave = poner ? "admin_texto" : "no_admin_texto", boton = T(poner ? "b_admin" : "b_no_admin");
  if (await preguntar({ titulo: boton + ": " + c.nombre, texto: T(clave), si: boton })) await hacer("administrador", { cuenta: c.id, poner });
}
async function borrarCuenta(c) {
  if (await preguntar({ titulo: T("borrar_a", { nombre: c.nombre }), texto: T("borrar_texto"), si: T("b_borrar"), peligro: true })) await hacer("borrar_cuenta", { cuenta: c.id });
}
async function lanzar(s) {
  const r = await preguntar({ titulo: T("lanzar_a", { nombre: s.nombre }), texto: T("lanzar_texto"), si: T("b_lanzar"), campos: [{ id: "minutos", etiqueta: T("minutos"), tipo: "number", min: 1, max: 10080, valor: s.minutos, obligado: true }] });
  if (r) await hacer("suceso_lanzar", { suceso: s.id, minutos: Number(r.minutos) });
}
async function programar(s) {
  const r = await preguntar({ titulo: T("programar_a", { nombre: s.nombre }), texto: T("programar_texto"), si: T("b_programar"), campos: [
    { id: "hora", etiqueta: T("hora"), tipo: "time", obligado: true }, { id: "minutos", etiqueta: T("minutos"), tipo: "number", min: 1, max: 10080, valor: s.minutos, obligado: true }] });
  if (r) await hacer("suceso_programar", { suceso: s.id, hora: r.hora.slice(0, 5), minutos: Number(r.minutos) });
}
async function precio(p) {
  const r = await preguntar({ titulo: T("precio_de", { nombre: p.nombre }), texto: T("precio_texto"), si: T("b_cambiar"), campos: [{ id: "pct", etiqueta: T("de_lo_normal"), tipo: "number", min: 0, max: 9999, valor: p.pct, obligado: true }] });
  if (r) await hacer("precio", { producto: p.id, pct: Number(r.pct) });
}
async function restaurar(c) {
  const r = await preguntar({ titulo: T("restaurar_de", { nombre: c.nombre }), texto: T("restaurar_texto"), si: T("b_restaurar"), peligro: true, campos: [{ id: "con_conf", etiqueta: T("con_conf"), tipo: "checkbox" }] });
  if (r) await hacer("restaurar", { copia: c.nombre, con_conf: r.con_conf });
}

// ------------------------------------------------------------------ las opciones
const todas = () => secciones.flatMap((s) => s.opciones);
const actual = (o) => (cambios.has(o.clave) ? cambios.get(o.clave) : "pendiente" in o ? o.pendiente : o.valor);

async function traerOpciones() {
  secciones = (await accion("opciones", {}, true)).datos;
  const grupo = $("op-grupo"), antes = grupo.value;
  grupo.replaceChildren(...secciones.map((s) => el("option", { value: s.id }, s.titulo)));
  if (secciones.some((s) => s.id === antes)) grupo.value = antes;
  verOpciones();
}
function apuntar(o, valor) {
  const serie = "pendiente" in o ? o.pendiente : o.valor;
  if (o.tipo !== "secreto" && String(valor) === String(serie)) cambios.delete(o.clave); else cambios.set(o.clave, valor);
  verPendientes();
}
function verPendientes() {
  poner($("op-pendientes"), cambios.size ? T("sin_guardar", { n: cambios.size, cuales: todas().filter((o) => cambios.has(o.clave)).map((o) => o.etiqueta).join(", ") }) : T("nada_sin_guardar"));
}
function campoDe(o) {
  const id = "opc-" + o.clave, valor = actual(o), describe = [id + "-ayuda"].concat(errores[o.clave] ? [id + "-error"] : []).join(" ");
  const comun = { id, "aria-describedby": describe, "aria-invalid": errores[o.clave] ? "true" : null };
  const ayuda = [o.ayuda, o.tipo === "sino" ? "" : o.admite, o.tipo === "secreto" ? T(o.puesto ? "secreto_puesto" : "secreto_vacio") : T("de_serie", { valor: o.defecto === "" ? T("vacio") : o.defecto }),
    "pendiente" in o ? T("espera_reinicio", { valor: o.valor === "" ? T("vacio") : o.valor }) : "", o.reinicio ? T("pide_reinicio") : ""].filter(Boolean).join(" ");
  let control;
  if (o.tipo === "sino") {
    control = el("input", { ...comun, type: "checkbox" });
    control.checked = valor === "si";
    control.addEventListener("change", () => apuntar(o, control.checked ? "si" : "no"));
  } else if (o.tipo === "eleccion") {
    control = el("select", comun, ...o.valores.map(([v, t]) => el("option", { value: v }, v + ": " + t)));
    control.value = valor;
    control.addEventListener("change", () => apuntar(o, control.value));
  } else {
    const secreto = o.tipo === "secreto", numero = o.tipo === "entero";
    control = el("input", { ...comun, type: secreto ? "password" : numero ? "number" : "text", autocomplete: secreto ? "new-password" : "off", maxlength: numero ? null : o.largo, min: o.min, max: o.max, step: numero ? 1 : null });
    control.value = secreto ? cambios.get(o.clave) || "" : valor;
    control.addEventListener("input", () => { if (secreto && control.value === "") { cambios.delete(o.clave); verPendientes(); } else apuntar(o, control.value); });
  }
  const etiqueta = el("label", { for: id }, o.etiqueta), partes = [];
  if (o.tipo === "sino") partes.push(el("div", { class: "campo casilla" }, control, etiqueta)); else partes.push(el("div", { class: "campo" }, etiqueta, control));
  if (errores[o.clave]) partes.push(el("p", { class: "error", id: id + "-error" }, T("error", { texto: errores[o.clave] })));
  partes.push(el("p", { class: "ayuda", id: id + "-ayuda" }, ayuda));
  if (o.tipo === "secreto" && o.puesto) {
    const quitar = el("input", { type: "checkbox", id: id + "-quitar" });
    quitar.checked = cambios.get(o.clave) === "";
    quitar.addEventListener("change", () => { control.value = ""; if (quitar.checked) apuntar(o, ""); else { cambios.delete(o.clave); verPendientes(); } });
    partes.push(el("div", { class: "campo casilla" }, quitar, el("label", { for: id + "-quitar" }, T("quitar_secreto", { nombre: o.etiqueta }))));
  }
  return el("div", {}, ...partes);
}
function verOpciones() {
  const busca = $("op-buscar").value.trim().toLowerCase(), s = secciones.find((x) => x.id === $("op-grupo").value) || secciones[0];
  const hay = busca ? todas().filter((o) => (o.etiqueta + " " + o.clave).toLowerCase().includes(busca)) : s.opciones;
  poner($("op-titulo"), busca ? T("encontradas", { n: hay.length }) : s.titulo);
  poner($("op-que"), busca ? "" : s.que);
  $("op-campos").replaceChildren(...hay.map(campoDe));
  verPendientes();
}
async function guardarOpciones(ev) {
  ev.preventDefault();
  if (!cambios.size) { decir(T("nada_sin_guardar")); return; }
  const delicadas = todas().filter((o) => cambios.has(o.clave) && o.delicada);
  if (delicadas.length && !(await preguntar({ titulo: T("delicadas"), texto: T("delicadas_texto", { cuales: delicadas.map((o) => o.etiqueta).join(", ") }), si: T("b_op_guardar"), peligro: true }))) return;
  const mandar = {};
  for (const o of todas()) if (cambios.has(o.clave)) mandar[o.clave] = cambios.get(o.clave);
  try {
    const r = await accion("ajustar", { cambios: mandar });
    errores = r.datos.errores || {};
    const malas = Object.keys(errores);
    if (malas.length) {
      const donde = secciones.find((s) => s.opciones.some((o) => o.clave in errores));
      $("op-buscar").value = "";
      $("op-grupo").value = donde.id;
      verOpciones();
      decir(r.texto, true);
      $("opc-" + donde.opciones.find((o) => o.clave in errores).clave).focus();
      return;
    }
    cambios.clear();
    const foco = document.activeElement && document.activeElement.id;
    await traerOpciones();
    if (foco && $(foco)) $(foco).focus();
    decir(r.texto);
  } catch (e) {
    if (!(e instanceof Fallo)) throw e;
    if (sesion) decir(e.message, true);
  }
}

// ------------------------------------------------------------------ los apartados
const APARTADOS = ["estado", "jugadores", "cuentas", "invitaciones", "calle", "registro", "copias", "opciones", "auditoria", "sesion"];
const PIDEN = { copias: "moderar", opciones: "todo", auditoria: "todo" };
function apartado() {
  const a = location.hash.slice(1);
  return APARTADOS.includes(a) && puede(PIDEN[a] || "ver") ? a : "estado";
}
function tituloPagina() {
  const cual = document.querySelector(`#apartados a[href="#${apartado()}"]`).textContent;
  return sesion ? `${cual}. ${T("titulo_de", { nombre: foto ? foto.nombre : sesion.nombre })}` : T("titulo");
}
async function ir(conFoco = true) {
  if (!sesion) return;
  const a = apartado();
  for (const x of APARTADOS) $("s-" + x).hidden = x !== a;
  for (const enlace of document.querySelectorAll("#apartados a")) {
    if (enlace.hash === "#" + a) enlace.setAttribute("aria-current", "page"); else enlace.removeAttribute("aria-current");
  }
  document.title = tituloPagina();
  if (conFoco) $("h-" + a).focus();
  try {
    if (a === "registro") lista($("l-registro"), lineas);
    if (["estado", "jugadores", "registro"].includes(a)) await refrescar();
    if (a === "cuentas" || a === "invitaciones") await traerCuentas(false);
    if (a === "calle") await traerCalle(false);
    if (a === "copias") await traerCopias();
    if (a === "opciones") await traerOpciones();
    if (a === "auditoria") await traerAuditoria();
  } catch (e) {
    if (!(e instanceof Fallo)) throw e;
    if (sesion) decir(e.message, true);
  }
}

// ------------------------------------------------------------------ la sesión
function dentro(d) {
  sesion = d;
  finSesion = Date.now() + d.queda * 1000;
  $("entrar").hidden = true;
  $("clave").value = "";
  $("apartados").hidden = false;
  for (const e of document.querySelectorAll("[data-nivel]")) e.hidden = !puede(e.dataset.nivel);
  clearInterval(reloj);
  let pasados = 0;
  reloj = setInterval(() => {
    pasados += 1;
    mirarSesion();
    if (pasados >= sesion?.refresco && $("solo").checked && !document.hidden) { pasados = 0; refrescar(true); }
  }, 1000);
}
/** Vuelve a la entrada: ha salido, o la sesión ya no vale. */
function fuera(motivo) {
  if (!sesion && !$("entrar").hidden) return;
  clearInterval(reloj);
  sesion = foto = null;
  desde = 0;
  lineas = [];
  cuentas = [];
  invitaciones = [];
  secciones = [];
  cambios.clear();
  cerrarPregunta();
  for (const id of ["l-estado", "l-registro", "l-calle", "op-campos"]) $(id).replaceChildren();
  for (const t of document.querySelectorAll("tbody")) t.replaceChildren();
  for (const x of APARTADOS) $("s-" + x).hidden = true;
  $("apartados").hidden = $("aviso-sesion").hidden = true;
  $("entrar").hidden = false;
  poner($("titular"), T("titulo"));
  document.title = T("titulo");
  if (motivo) decir(motivo, true);
  $("clave").focus();
}
function mirarSesion() {
  if (!sesion) return;
  const queda = (finSesion - Date.now()) / 1000, poco = queda < 120;
  if (poco && !avisado) { avisado = true; $("aviso-sesion").hidden = false; $("aviso-sesion-texto").textContent = T("caduca_pronto"); }
  if (!poco && avisado) {
    avisado = false;
    if ($("aviso-sesion").contains(document.activeElement)) $("h-" + apartado()).focus();
    $("aviso-sesion").hidden = true;
    $("aviso-sesion-texto").textContent = "";
  }
  if (queda < -2) refrescar(true);                            // el servidor dirá que ha caducado, y se vuelve a la entrada
}

/** Que un botón no se pulse dos veces mientras se espera, sin quitarle el foco. */
async function unaVez(boton, que) {
  if (boton.getAttribute("aria-disabled") === "true") return;
  boton.setAttribute("aria-disabled", "true");
  try { await que(); } finally { boton.removeAttribute("aria-disabled"); }
}

async function empezar() {
  textos = await (await fetch("/textos.json", { cache: "no-store" })).json();
  document.querySelectorAll("[data-hacer]").forEach((b) => b.addEventListener("click", () => unaVez(b, () => ACCIONES[b.dataset.hacer]())));
  $("f-entrar").addEventListener("submit", (ev) => {
    ev.preventDefault();
    unaVez(ev.submitter || $("f-entrar").querySelector("button"), async () => {
      try {
        dentro(await pedir("/api/entrar", { clave: $("clave").value, cliente: "web" }));
        decir(T("dentro_ya", { nombre: sesion.nombre }));
        await ir();
        if (!foto) await refrescar();
      } catch (e) {
        if (!(e instanceof Fallo)) throw e;
        decir(e.message, true);
        $("clave").focus();
        $("clave").select();
      }
    });
  });
  $("f-orden").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const texto = $("orden").value.trim();
    if (!texto) { decir(T("escribe_orden"), true); return; }
    if (await hacer("orden", { texto })) $("orden").value = "";
  });
  $("f-clave").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    if ($("nueva").value !== $("nueva2").value) { decir(T("no_iguales"), true); $("nueva2").focus(); return; }
    try {
      decir((await pedir("/api/clave", { actual: $("actual").value, nueva: $("nueva").value })).texto);
      $("f-clave").reset();
    } catch (e) {
      if (!(e instanceof Fallo)) throw e;
      decir(e.message, true);
      $(e.codigo === "clave" ? "actual" : "nueva").focus();
    }
  });
  $("b-salir").addEventListener("click", async () => {
    try { await pedir("/api/salir", {}); fuera(""); decir(T("has_salido")); } catch (e) { if (!(e instanceof Fallo)) throw e; fuera(e.message); }
  });
  $("b-refrescar").addEventListener("click", async () => { await refrescar(); if (sesion && !sinRed) decir(T("al_dia")); });
  $("b-seguir").addEventListener("click", async () => { await refrescar(); mirarSesion(); });
  $("buscar-cuenta").addEventListener("input", verCuentas);
  $("op-grupo").addEventListener("change", () => { $("op-buscar").value = ""; verOpciones(); });
  $("op-buscar").addEventListener("input", verOpciones);
  $("f-opciones").addEventListener("submit", guardarOpciones);
  $("b-op-dejar").addEventListener("click", () => { cambios.clear(); errores = {}; verOpciones(); decir(T("dejado")); });
  $("b-op-serie").addEventListener("click", () => {
    const s = secciones.find((x) => x.id === $("op-grupo").value);
    $("op-buscar").value = "";
    for (const o of s.opciones) if (o.tipo !== "secreto") apuntar(o, o.defecto);
    verOpciones();
    decir(T("puestos_serie", { nombre: s.titulo }));
  });
  // El enlace de saltar lleva al apartado en el que se está, sin cambiar de apartado.
  document.querySelector(".salto").addEventListener("click", (ev) => { ev.preventDefault(); (sesion ? $("h-" + apartado()) : $("h-entrar")).focus(); });
  window.addEventListener("hashchange", () => ir());
  document.addEventListener("visibilitychange", () => { if (!document.hidden && sesion && $("solo").checked) refrescar(true); });
  window.addEventListener("beforeunload", (ev) => { if (cambios.size) ev.preventDefault(); });
  const d = await pedir("/api/sesion");
  if (d.dentro) { dentro(d); await ir(false); if (!foto) await refrescar(); } else fuera("");
}
empezar().catch(() => { if (!sesion) $("entrar").hidden = true; $("sin-cargar").hidden = false; });
