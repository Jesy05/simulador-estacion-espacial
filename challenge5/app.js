// Interfaz del simulador SPIKE Prime (Challenge #5).
// La simulación completa (validación con ast, física, sensores, misión) está en spike_sim.py,
// que corre con Python 3 dentro del navegador gracias a Pyodide. Aquí solo se dibuja:
// el escenario editable, el editor, la reproducción del recorrido y las lecturas.

const PROGRAMAS = [
  ["mision_optimizada.py", "Misión · versión ajustada (optimizada)"],
  ["mision_inicial.py", "Misión · versión inicial"],
  ["prueba_color.py", "Prueba · sensor de color"],
  ["prueba_tacto.py", "Prueba · sensor de fuerza (tacto)"],
  ["prueba_ultrasonido.py", "Prueba · sensor de distancia"],
  ["prueba_rodear_obstaculo.py", "Prueba · frenar y rodear un obstáculo"],
  ["prueba_no_compatible.py", "Prueba · instrucción no compatible"],
  ["prueba_ciclo_infinito.py", "Prueba · ciclo sin fin"],
  ["prueba_puerto_equivocado.py", "Prueba · puerto equivocado"],
];
const COLOR_CSS = { WHITE: "#ffffff", BLACK: "#111827", BLUE: "#3b82f6", YELLOW: "#facc15", RED: "#ef4444",
  GREEN: "#22c55e", AZURE: "#38bdf8", MAGENTA: "#d946ef", PURPLE: "#8b5cf6", TURQUOISE: "#14b8a6",
  ORANGE: "#f97316", UNKNOWN: "#64748b" };
const NOMBRE_ES = { WHITE: "blanco", BLACK: "negro", BLUE: "azul", YELLOW: "amarillo", RED: "rojo", GREEN: "verde",
  AZURE: "celeste", MAGENTA: "magenta", PURPLE: "morado", TURQUOISE: "turquesa", ORANGE: "naranja", UNKNOWN: "desconocido" };
const CLAVE_ESCENARIO = "c5-escenario-v1";

const $ = (s) => document.querySelector(s);
const app = {
  py: null, porDefecto: null, escenario: null, seleccionado: null,
  resultado: null, reproduciendo: false, tSim: 0, indice: 0, raf: null, ultimoReal: 0, eventosMostrados: 0,
};

// ---------------------------------------------------------------------------
// Arranque
// ---------------------------------------------------------------------------
async function iniciar() {
  const sel = $("#programa");
  for (const [archivo, nombre] of PROGRAMAS) sel.add(new Option(nombre, archivo));
  enlazar();
  try {
    const py = await loadPyodide();
    const v = "?v=" + Date.now();
    py.FS.writeFile("simulador.py", await (await fetch("../simulador.py" + v)).text());
    py.FS.writeFile("spike_sim.py", await (await fetch("spike_sim.py" + v)).text());
    py.runPython("import sys; sys.path.insert(0, '.'); import spike_sim, json");
    app.py = py;
    app.porDefecto = JSON.parse(py.runPython("json.dumps(spike_sim.escenario_por_defecto())"));
    app.escenario = cargarEscenarioGuardado() || clonar(app.porDefecto);
    $("#estado-python").textContent = "Python " + py.runPython("sys.version.split()[0]") + " listo";
    $("#estado-python").className = "pildora listo";
    $("#btn-ejecutar").disabled = false;
    await cargarPrograma(sel.value);
    reiniciarRobot();
  } catch (e) {
    console.error(e);
    $("#estado-python").textContent = "No se pudo cargar Python";
    $("#estado-python").className = "pildora error";
    resultado("error", "No se pudo cargar el intérprete de Python. Revisa tu conexión y recarga la página.");
  }
}

const clonar = (o) => JSON.parse(JSON.stringify(o));

function cargarEscenarioGuardado() {
  try {
    const t = localStorage.getItem(CLAVE_ESCENARIO);
    return t ? JSON.parse(t) : null;
  } catch { return null; }
}
function guardarEscenario() {
  try { localStorage.setItem(CLAVE_ESCENARIO, JSON.stringify(app.escenario)); } catch { /* sin almacenamiento */ }
}

async function cargarPrograma(archivo) {
  const texto = await (await fetch("programas/" + archivo + "?v=" + Date.now())).text();
  $("#codigo").value = texto;
  pintarEditor();
  $("#codigo").scrollTop = 0;
  sincronizarScroll();
}

// ---------------------------------------------------------------------------
// Dibujo del campo (SVG en milímetros)
// ---------------------------------------------------------------------------
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, padre) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (padre) padre.appendChild(e);
  return e;
}
function texto(padre, x, y, t, attrs = {}) {
  const e = el("text", { x, y, "font-size": 26, fill: "#334155", "font-weight": 700, ...attrs }, padre);
  e.textContent = t;
  return e;
}

function dibujarCampo(cuadro) {
  const svg = $("#campo");
  svg.innerHTML = "";
  const esc = app.escenario;
  const W = esc.campo.ancho, H = esc.campo.alto;
  el("rect", { x: -20, y: -20, width: W + 40, height: H + 40, rx: 14, fill: "#1e293b" }, svg);   // borde
  el("rect", { x: 0, y: 0, width: W, height: H, fill: "#f8fafc" }, svg);
  const grilla = el("g", { stroke: "#e2e8f0", "stroke-width": 2 }, svg);
  for (let x = 100; x < W; x += 100) el("line", { x1: x, y1: 0, x2: x, y2: H }, grilla);
  for (let y = 100; y < H; y += 100) el("line", { x1: 0, y1: y, x2: W, y2: y }, grilla);

  const s = esc.salida;
  el("rect", { x: s.x, y: s.y, width: s.w, height: s.h, fill: "#dcfce7", stroke: "#16a34a", "stroke-width": 5, "stroke-dasharray": "18 10", rx: 8 }, svg);
  texto(svg, s.x + 12, s.y + 32, "SALIDA", { fill: "#15803d" });
  for (const z of esc.zonas) {
    el("rect", { x: z.x, y: z.y, width: z.w, height: z.h, fill: COLOR_CSS[z.color], opacity: .55, stroke: "#ca8a04", "stroke-width": 5, rx: 8 }, svg);
    texto(svg, z.x + 12, z.y + 32, "PLATAFORMA DE ENSAMBLAJE", { fill: "#854d0e", "font-size": 22 });
  }
  for (const m of esc.marcas)
    el("rect", { x: m.x, y: m.y, width: m.w, height: m.h, fill: COLOR_CSS[m.color], opacity: .9, rx: 4 }, svg);

  // obstáculos (arrastrables)
  for (const o of esc.obstaculos) {
    const g = el("g", { class: app.reproduciendo ? "" : "arrastrable", "data-obstaculo": o.id }, svg);
    el("rect", { x: o.x - o.w / 2, y: o.y - o.h / 2, width: o.w, height: o.h, rx: 6,
      fill: "#475569", stroke: app.seleccionado === o.id ? "#f59e0b" : "#1e293b", "stroke-width": app.seleccionado === o.id ? 10 : 4 }, g);
    for (let i = -1; i <= 1; i += 2)
      el("line", { x1: o.x - o.w / 2 + 12, y1: o.y + i * o.h / 5, x2: o.x + o.w / 2 - 12, y2: o.y + i * o.h / 5, stroke: "#64748b", "stroke-width": 4 }, g);
  }

  // componentes del cohete
  const posiciones = cuadro ? cuadro[6] : null;
  for (const c of esc.componentes) {
    const [x, y] = posiciones ? posiciones[c.id] : [c.x, c.y];
    const g = el("g", {}, svg);
    if (c.id === "punta") {
      el("path", { d: `M${x} ${y - c.h / 2} L${x + c.w / 2} ${y + c.h / 2} L${x - c.w / 2} ${y + c.h / 2} Z`, fill: c.color, stroke: "#7f1d1d", "stroke-width": 4 }, g);
    } else {
      el("rect", { x: x - c.w / 2, y: y - c.h / 2, width: c.w, height: c.h, rx: 8, fill: c.color, stroke: "#1e3a8a", "stroke-width": 4 }, g);
      el("circle", { cx: x, cy: y, r: 10, fill: "#bfdbfe" }, g);
    }
    texto(svg, x, y + c.h / 2 + 28, c.id === "punta" ? "PUNTA" : "SECCIÓN", { "text-anchor": "middle", "font-size": 20, fill: c.id === "punta" ? "#b91c1c" : "#1d4ed8" });
  }

  // robot
  const r = cuadro ? { x: cuadro[1], y: cuadro[2], rumbo: cuadro[3], pinza: cuadro[4], dist: cuadro[9] }
                   : { x: esc.robot.x, y: esc.robot.y, rumbo: esc.robot.rumbo || 0, pinza: 0, dist: app.lecturaViva?.distancia ?? -1 };
  dibujarRobot(svg, r);
}

function dibujarRobot(svg, r) {
  const g = el("g", { transform: `translate(${r.x} ${r.y}) rotate(${r.rumbo})`, class: app.reproduciendo ? "" : "arrastrable", "data-robot": "1" }, svg);
  // rayo del sensor de distancia
  if (r.dist !== -1 && r.dist != null)
    el("line", { x1: 100, y1: 0, x2: 100 + r.dist, y2: 0, stroke: "#f97316", "stroke-width": 4, "stroke-dasharray": "14 10", opacity: .85 }, g);
  // ruedas (C izquierda = y negativa, D derecha = y positiva)
  el("rect", { x: -28, y: -82, width: 56, height: 20, rx: 6, fill: "#111827" }, g);
  el("rect", { x: -28, y: 62, width: 56, height: 20, rx: 6, fill: "#111827" }, g);
  // cuerpo
  el("rect", { x: -60, y: -65, width: 162, height: 130, rx: 18, fill: "#facc15", stroke: "#a16207", "stroke-width": 5 }, g);
  el("rect", { x: -38, y: -40, width: 80, height: 80, rx: 10, fill: "#ffffff", stroke: "#94a3b8", "stroke-width": 4 }, g);  // hub
  el("path", { d: "M-10 -18 L22 0 L-10 18 Z", fill: "#2563eb" }, g);                                                        // flecha de orientación
  // pinza (motor A)
  const abre = 48 - (Math.min(90, r.pinza) / 90) * 26;
  for (const sgn of [-1, 1]) el("path", { d: `M104 ${sgn * 50} L150 ${sgn * abre} L172 ${sgn * (abre - 6)}`, fill: "none", stroke: "#334155", "stroke-width": 9, "stroke-linecap": "round" }, g);
  // sensores
  el("rect", { x: 100, y: -30, width: 6, height: 60, fill: "#f97316" }, g);              // B fuerza
  el("rect", { x: 92, y: -16, width: 14, height: 32, rx: 3, fill: "#0f172a" }, g);       // F distancia
  el("circle", { cx: 88, cy: 0, r: 8, fill: "#22d3ee", stroke: "#0e7490", "stroke-width": 3 }, g); // E color
  const etiquetas = [["A", 150, -72], ["B", 116, -44], ["E", 70, -24], ["F", 120, 36], ["C", 0, -98], ["D", 0, 114]];
  for (const [t, x, y] of etiquetas) {
    const tg = el("g", { transform: `translate(${x} ${y}) rotate(${-r.rumbo})` }, g);
    el("circle", { cx: 0, cy: -7, r: 15, fill: "#0f172a", opacity: .85 }, tg);
    const tt = el("text", { x: 0, y: 0, "text-anchor": "middle", "font-size": 20, fill: "#f8fafc", "font-weight": 800 }, tg);
    tt.textContent = t;
  }
}

// ---------------------------------------------------------------------------
// Edición del escenario: arrastrar, agregar, borrar, girar la salida
// ---------------------------------------------------------------------------
function puntoSVG(evt) {
  const svg = $("#campo");
  const p = svg.createSVGPoint();
  p.x = evt.clientX; p.y = evt.clientY;
  return p.matrixTransform(svg.getScreenCTM().inverse());
}

function escenarioCambiado() {
  guardarEscenario();
  app.resultado = null;
  actualizarLecturaViva();
  dibujarCampo(null);
}

function actualizarLecturaViva() {
  if (!app.py) return;
  const r = JSON.parse(app.py.globals.get("spike_sim").sensores_json(JSON.stringify(app.escenario)));
  app.lecturaViva = r;
  mostrarSensores({ color: r.color, presionado: r.presionado, distancia: r.distancia, pinza: 0, yaw: 0, matriz: "" });
  if (r.choca) resultado("incompleta", "El robot está encima de un obstáculo o fuera del campo: muévelo antes de ejecutar.");
}

function enlazarArrastre() {
  const svg = $("#campo");
  let arrastre = null;
  svg.addEventListener("pointerdown", (e) => {
    if (app.reproduciendo || !app.escenario) return;
    const obst = e.target.closest("[data-obstaculo]");
    const robot = e.target.closest("[data-robot]");
    const p = puntoSVG(e);
    if (obst) {
      const o = app.escenario.obstaculos.find((o) => o.id === obst.dataset.obstaculo);
      app.seleccionado = o.id;
      arrastre = { obj: o, dx: p.x - o.x, dy: p.y - o.y };
    } else if (robot) {
      const r = app.escenario.robot;
      arrastre = { obj: r, dx: p.x - r.x, dy: p.y - r.y };
    } else {
      app.seleccionado = null;
    }
    $("#btn-eliminar").disabled = !app.seleccionado;
    if (arrastre) svg.setPointerCapture(e.pointerId);
    dibujarCampo(null);
  });
  svg.addEventListener("pointermove", (e) => {
    if (!arrastre) return;
    const p = puntoSVG(e);
    const { ancho, alto } = app.escenario.campo;
    arrastre.obj.x = Math.round(Math.max(0, Math.min(ancho, p.x - arrastre.dx)) / 5) * 5;
    arrastre.obj.y = Math.round(Math.max(0, Math.min(alto, p.y - arrastre.dy)) / 5) * 5;
    app.lecturaViva && actualizarLecturaViva();
    dibujarCampo(null);
  });
  const soltar = () => { if (arrastre) { arrastre = null; escenarioCambiado(); } };
  svg.addEventListener("pointerup", soltar);
  svg.addEventListener("pointercancel", soltar);
}

function agregarObstaculo() {
  if (app.reproduciendo) return;
  const id = "o" + Date.now();
  app.escenario.obstaculos.push({ id, x: 900, y: 650, w: 120, h: 120 });
  app.seleccionado = id;
  $("#btn-eliminar").disabled = false;
  escenarioCambiado();
}

function eliminarObstaculo() {
  if (app.reproduciendo || !app.seleccionado) return;
  app.escenario.obstaculos = app.escenario.obstaculos.filter((o) => o.id !== app.seleccionado);
  app.seleccionado = null;
  $("#btn-eliminar").disabled = true;
  escenarioCambiado();
}

function girarSalida(grados) {
  if (app.reproduciendo) return;
  app.escenario.robot.rumbo = ((app.escenario.robot.rumbo || 0) + grados + 360) % 360;
  escenarioCambiado();
}

// ---------------------------------------------------------------------------
// Editor
// ---------------------------------------------------------------------------
const esc = (t) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const KW = /\b(async|await|def|return|if|elif|else|while|for|in|break|continue|pass|import|from|and|or|not|True|False|None)\b/g;

function colorear(linea) {
  let codigo = linea, comentario = "";
  let enCadena = null;
  for (let i = 0; i < linea.length; i++) {
    const ch = linea[i];
    if (enCadena) { if (ch === enCadena) enCadena = null; }
    else if (ch === '"' || ch === "'") enCadena = ch;
    else if (ch === "#") { codigo = linea.slice(0, i); comentario = linea.slice(i); break; }
  }
  const partes = codigo.split(/("[^"]*"|'[^']*')/);
  const html = partes.map((p, i) => {
    if (i % 2) return `<span class="str">${esc(p)}</span>`;
    return esc(p)
      .replace(KW, '<span class="kw">$1</span>')
      .replace(/\b(motor_pair|motor|runloop|color_sensor|distance_sensor|force_sensor|light_matrix|sound|motion_sensor|port|color)\b(?=\.)/g, '<span class="api">$1</span>')
      .replace(/\b(\d+(\.\d+)?)\b/g, '<span class="num">$1</span>');
  }).join("");
  return html + (comentario ? `<span class="com">${esc(comentario)}</span>` : "");
}

function pintarEditor(marcada = null, tipo = "actual") {
  const lineas = $("#codigo").value.split("\n");
  $("#resaltado").innerHTML = lineas.map((l, i) =>
    `<span class="linea${marcada === i + 1 ? " " + tipo : ""}">${colorear(l) || " "}</span>`).join("");
  $("#numeros").textContent = lineas.map((_, i) => i + 1).join("\n");
  sincronizarScroll();
}
function sincronizarScroll() {
  const ta = $("#codigo");
  $("#resaltado").scrollTop = ta.scrollTop;
  $("#resaltado").scrollLeft = ta.scrollLeft;
  $("#numeros").scrollTop = ta.scrollTop;
}
function verLinea(linea) {
  const ta = $("#codigo");
  const y = (linea - 1) * 21;
  if (y < ta.scrollTop + 40 || y > ta.scrollTop + ta.clientHeight - 60) {
    ta.scrollTop = Math.max(0, y - ta.clientHeight / 2);
    sincronizarScroll();
  }
}

// ---------------------------------------------------------------------------
// Ejecución y reproducción
// ---------------------------------------------------------------------------
function resultado(tipo, textoR) {
  const r = $("#resultado");
  r.className = "resultado" + (tipo ? " " + tipo : "");
  r.textContent = textoR;
}

function bloquear(si) {
  app.reproduciendo = si;
  for (const id of ["#btn-ejecutar", "#btn-agregar", "#btn-eliminar", "#btn-escenario", "#btn-reiniciar", "#programa", "#btn-girar-izq", "#btn-girar-der", "#tab-python", "#tab-bloques"])
    $(id).disabled = si || (id === "#btn-eliminar" && !app.seleccionado);
  $("#codigo").readOnly = si;
}

function ejecutar() {
  if (!app.py || app.reproduciendo) return;
  resultado("", "Ejecutando el programa en Python…");
  $("#btn-ejecutar").disabled = true;
  setTimeout(ejecutarAhora, 30);      // deja que la página muestre el aviso antes de calcular
}

function ejecutarAhora() {
  $("#btn-ejecutar").disabled = false;
  if (app.vista === "bloques") { $("#codigo").value = BLOQUES_SPIKE.codigo(); pintarEditor(); }
  const r = JSON.parse(app.py.globals.get("spike_sim").ejecutar_json($("#codigo").value, JSON.stringify(app.escenario)));
  app.resultado = r;
  $("#registro").innerHTML = "";
  $("#lecturas").innerHTML = "";
  app.eventosMostrados = 0;
  marcarOperaciones(0);
  if (r.error && r.error.tipo === "codigo") {
    pintarEditor(r.error.linea, "error");
    verLinea(r.error.linea);
    registrar(r.error.mensaje, "error");
    resultado("error", r.error.mensaje);
    dibujarCampo(r.cuadros[0]);
    return;
  }
  resultado("", "Ejecutando…");
  app.tSim = 0;
  app.indice = 0;
  app.ultimoReal = performance.now();
  bloquear(true);
  app.seleccionado = null;
  app.raf = requestAnimationFrame(cuadroAnimacion);
}

function cuadroAnimacion(ahora) {
  if (!app.reproduciendo) return;
  const r = app.resultado;
  app.tSim += ((ahora - app.ultimoReal) / 1000) * Number($("#velocidad").value);
  app.ultimoReal = ahora;
  while (app.indice < r.cuadros.length - 1 && r.cuadros[app.indice + 1][0] <= app.tSim) app.indice++;
  mostrarCuadro(r.cuadros[app.indice]);
  if (app.indice >= r.cuadros.length - 1) return terminar();
  app.raf = requestAnimationFrame(cuadroAnimacion);
}

function mostrarCuadro(c) {
  dibujarCampo(c);
  $("#tiempo").textContent = c[0].toFixed(2).replace(".", ",") + " s";
  mostrarSensores({ color: c[7], presionado: c[8], distancia: c[9], pinza: c[4], yaw: c[12], matriz: c[10], sujeto: c[5] });
  if (c[11]) { pintarEditor(c[11]); verLinea(c[11]); }
  const r = app.resultado;
  while (app.eventosMostrados < Math.min(c[13], r.eventos.length)) {
    const ev = r.eventos[app.eventosMostrados++];
    registrar(`${ev.t.toFixed(2)} s · L${ev.linea} · ${ev.texto}`, ev.tipo);
  }
  marcarOperaciones(c[0]);
  mostrarLecturas(c[0]);
}

function mostrarSensores(s) {
  $("#s-color").innerHTML = `<i class="muestra" style="background:${COLOR_CSS[s.color]}"></i> ${NOMBRE_ES[s.color] || s.color}`;
  $("#s-fuerza").textContent = s.presionado ? "presionado" : "libre";
  $("#s-fuerza").style.color = s.presionado ? "#fca5a5" : "";
  $("#s-distancia").textContent = s.distancia === -1 ? "sin lectura (-1)" : `${s.distancia} mm`;
  const cerrada = s.pinza >= 60;
  $("#s-pinza").textContent = `${cerrada ? "cerrada" : s.pinza > 0 ? "moviéndose" : "abierta"} · ${Math.round(s.pinza)}°` +
    (s.sujeto ? ` · ${s.sujeto === "punta" ? "punta" : "sección"}` : "");
  $("#s-yaw").textContent = (s.yaw / 10).toFixed(1).replace(".", ",") + "°";
  $("#s-matriz").textContent = s.matriz || "—";
}

function marcarOperaciones(t) {
  const ops = app.resultado?.resumen.operaciones || {};
  $("#op1").classList.toggle("lograda", ops.seccion != null && ops.seccion <= t);
  $("#op2").classList.toggle("lograda", ops.punta != null && ops.punta <= t);
  $("#op1").textContent = (ops.seccion != null && ops.seccion <= t ? "✔ " : "") + "Operación 1 · sección";
  $("#op2").textContent = (ops.punta != null && ops.punta <= t ? "✔ " : "") + "Operación 2 · punta";
}

function mostrarLecturas(t) {
  const filas = app.resultado.lecturas.filter((l) => l.t <= t);
  // se muestran los cambios de valor (y siempre la última lectura) para no repetir cientos de filas iguales
  const resumen = [];
  let previo = {};
  for (const l of filas) {
    const clave = l.sensor;
    if (previo[clave] !== JSON.stringify(l.valor)) resumen.push(l);
    previo[clave] = JSON.stringify(l.valor);
  }
  const ultimas = resumen.slice(-60).reverse();
  $("#lecturas").innerHTML = ultimas.map((l) => {
    let v = l.valor;
    if (l.sensor === "color") v = NOMBRE_ES[v] || v;
    if (typeof v === "boolean") v = v ? "presionado" : "libre";
    return `<tr><td>${l.t.toFixed(2)}</td><td>${l.linea}</td><td>${l.sensor}</td><td>${l.puerto}</td><td>${v}</td></tr>`;
  }).join("");
}

function terminar(porUsuario = false) {
  cancelAnimationFrame(app.raf);
  bloquear(false);
  const r = app.resultado;
  const s = r.resumen;
  const resumen = `Tiempo simulado ${s.tiempo_s.toFixed(2).replace(".", ",")} s · operaciones logradas ${s.logradas} de 2 · ` +
    `contactos ${s.contactos} · bloqueos ${s.bloqueos}.`;
  if (porUsuario) {
    resultado("incompleta", `Detenido por el usuario a los ${app.tSim.toFixed(2).replace(".", ",")} s.`);
    return;
  }
  mostrarCuadro(r.cuadros[r.cuadros.length - 1]);
  if (r.error) {
    pintarEditor(r.error.linea, "error");
    verLinea(r.error.linea);
    registrar(r.error.mensaje, "error");
    resultado("error", r.error.mensaje + " " + resumen);
  } else if (s.estado === "completada") {
    pintarEditor();
    resultado("completada", "Misión completada: sección integrada y punta colocada. " + resumen);
  } else {
    pintarEditor();
    resultado("incompleta", "Programa terminado. " + resumen);
  }
}

function detener() {
  if (app.reproduciendo) terminar(true);
}

function reiniciarRobot() {
  detener();
  app.resultado = null;
  $("#registro").innerHTML = "";
  $("#lecturas").innerHTML = "";
  $("#tiempo").textContent = "0,00 s";
  marcarOperaciones(0);
  pintarEditor();
  actualizarLecturaViva();
  dibujarCampo(null);
  resultado("", "Listo. Escribe o carga un programa y pulsa ▶ Ejecutar.");
}

function registrar(t, tipo = "") {
  const d = document.createElement("div");
  d.className = tipo;
  d.textContent = t;
  const r = $("#registro");
  r.appendChild(d);
  r.scrollTop = r.scrollHeight;
}

// ---------------------------------------------------------------------------
// Vista de bloques (Blockly): genera el Python de SPIKE Prime
// ---------------------------------------------------------------------------
app.vista = "python";
function cambiarVista(vista) {
  if (app.reproduciendo || vista === app.vista) return;
  app.vista = vista;
  $("#tab-python").classList.toggle("activa", vista === "python");
  $("#tab-bloques").classList.toggle("activa", vista === "bloques");
  $("#blockly").hidden = vista !== "bloques";
  $("#vista-python").hidden = vista !== "python";
  $("#aviso-vista").hidden = false;
  if (vista === "bloques") {
    if (!app.bloquesListos) {
      BLOQUES_SPIKE.crear($("#blockly"), (codigo) => { if (app.vista === "bloques") { $("#codigo").value = codigo; pintarEditor(); } });
      app.bloquesListos = true;
    }
    BLOQUES_SPIKE.redimensionar();
    $("#codigo").value = BLOQUES_SPIKE.codigo();
    pintarEditor();
  }
}

// ---------------------------------------------------------------------------
// Eventos
// ---------------------------------------------------------------------------
function enlazar() {
  $("#tab-python").addEventListener("click", () => cambiarVista("python"));
  $("#tab-bloques").addEventListener("click", () => cambiarVista("bloques"));
  window.addEventListener("resize", () => BLOQUES_SPIKE.redimensionar());
  enlazarArrastre();
  $("#btn-ejecutar").addEventListener("click", ejecutar);
  $("#btn-detener").addEventListener("click", detener);
  $("#btn-reiniciar").addEventListener("click", reiniciarRobot);
  $("#btn-agregar").addEventListener("click", agregarObstaculo);
  $("#btn-eliminar").addEventListener("click", eliminarObstaculo);
  $("#btn-girar-izq").addEventListener("click", () => girarSalida(-15));
  $("#btn-girar-der").addEventListener("click", () => girarSalida(15));
  $("#btn-escenario").addEventListener("click", () => {
    if (app.reproduciendo) return;
    app.escenario = clonar(app.porDefecto);
    app.seleccionado = null;
    $("#btn-eliminar").disabled = true;
    escenarioCambiado();
    reiniciarRobot();
  });
  $("#programa").addEventListener("change", async (e) => {
    cambiarVista("python");            // los programas de ejemplo están escritos en Python
    await cargarPrograma(e.target.value);
    reiniciarRobot();
  });
  document.addEventListener("keydown", (e) => {
    if ((e.key === "Delete" || e.key === "Supr") && document.activeElement !== $("#codigo")) eliminarObstaculo();
  });
  const ta = $("#codigo");
  ta.addEventListener("input", () => pintarEditor());
  ta.addEventListener("scroll", sincronizarScroll);
  ta.addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      ta.setRangeText("    ", ta.selectionStart, ta.selectionEnd, "end");
      pintarEditor();
    }
  });
}

iniciar();
