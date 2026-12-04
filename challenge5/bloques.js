// Bloques de SPIKE Prime para el Challenge #5 (Blockly).
// Los bloques generan Python con la sintaxis de SPIKE Prime; ese código pasa por la misma
// validación con ast y el mismo simulador (spike_sim.py) que el código escrito a mano.

const BLOQUES_SPIKE = (() => {
  const gen = (window.python && python.pythonGenerator) || Blockly.Python;
  const ATOM = 0, NADA = 99;
  const val = (b, nombre, defecto = "0") => gen.valueToCode(b, nombre, NADA) || defecto;
  const def = (tipo, json, codigo) => {
    Blockly.Blocks[tipo] = { init() { this.jsonInit(json); } };
    gen.forBlock[tipo] = codigo;
  };
  const PAR = "motor_pair.PAIR_1";

  // ---------- programa principal ----------
  def("spike_main", {
    message0: "⚑ al iniciar la misión %1 %2", args0: [{ type: "input_dummy" }, { type: "input_statement", name: "CUERPO" }],
    colour: 270, tooltip: "async def main(): … runloop.run(main())",
  }, (b) => {
    gen.definitions_["import_hub"] = "from hub import port, light_matrix, sound, motion_sensor";
    gen.definitions_["import_spike"] = "import motor_pair, motor, runloop, color_sensor, distance_sensor, force_sensor, color";
    const cuerpo = gen.statementToCode(b, "CUERPO");
    return `async def main():\n${gen.INDENT}motor_pair.pair(${PAR}, port.C, port.D)\n${cuerpo}\n\nrunloop.run(main())\n`;
  });

  // ---------- movimiento ----------
  const num = (nombre) => ({ type: "input_value", name: nombre, check: "Number" });
  def("spike_avanzar_cm", {
    message0: "avanzar %1 cm a velocidad %2", args0: [num("CM"), num("VEL")], inputsInline: true,
    previousStatement: null, nextStatement: null, colour: 210,
    tooltip: "Avanza (o retrocede con un número negativo) la distancia indicada. 1 vuelta de rueda = 17,59 cm",
  }, (b) => `await motor_pair.move_for_degrees(${PAR}, int(${val(b, "CM")} / 17.59 * 360), 0, velocity=${val(b, "VEL", "400")})\n`);

  def("spike_mover_grados", {
    message0: "mover %1 grados de rueda, dirección %2, velocidad %3", args0: [num("GRADOS"), num("DIR"), num("VEL")],
    inputsInline: true, previousStatement: null, nextStatement: null, colour: 210,
    tooltip: "motor_pair.move_for_degrees: dirección 0 = recto, 100 = gira a la derecha, -100 = a la izquierda",
  }, (b) => `await motor_pair.move_for_degrees(${PAR}, int(${val(b, "GRADOS")}), int(${val(b, "DIR")}), velocity=${val(b, "VEL", "400")})\n`);

  def("spike_girar", {
    message0: "girar %1", args0: [{ type: "field_dropdown", name: "LADO",
      options: [["90° a la derecha", "D"], ["90° a la izquierda", "I"], ["media vuelta", "M"]] }],
    previousStatement: null, nextStatement: null, colour: 210, tooltip: "Gira en su lugar (180° de rueda = 90° del robot)",
  }, (b) => {
    const lado = b.getFieldValue("LADO");
    const grados = lado === "M" ? 360 : 180, dir = lado === "I" ? -100 : 100;
    return `await motor_pair.move_for_degrees(${PAR}, ${grados}, ${dir}, velocity=300)\n`;
  });

  def("spike_encender", {
    message0: "encender motores: dirección %1 velocidad %2", args0: [num("DIR"), num("VEL")], inputsInline: true,
    previousStatement: null, nextStatement: null, colour: 210, tooltip: "motor_pair.move: el robot avanza sin parar hasta que lo detengas",
  }, (b) => `motor_pair.move(${PAR}, int(${val(b, "DIR")}), velocity=${val(b, "VEL", "400")})\n`);

  def("spike_detener", {
    message0: "detener motores", previousStatement: null, nextStatement: null, colour: 210,
  }, () => `motor_pair.stop(${PAR})\n`);

  // ---------- pinza ----------
  def("spike_pinza", {
    message0: "%1 la pinza", args0: [{ type: "field_dropdown", name: "ACCION", options: [["cerrar", "C"], ["abrir", "A"]] }],
    previousStatement: null, nextStatement: null, colour: 20, tooltip: "Motor A: 90° cierra la pinza, -90° la abre",
  }, (b) => `await motor.run_for_degrees(port.A, ${b.getFieldValue("ACCION") === "C" ? 90 : -90}, 300)\n`);

  // ---------- sensores ----------
  def("spike_color", { message0: "color bajo el sensor (E)", output: "Number", colour: 160 },
    () => ["color_sensor.color(port.E)", ATOM]);
  def("spike_color_valor", {
    message0: "%1", args0: [{ type: "field_dropdown", name: "C", options: [["azul", "BLUE"], ["amarillo", "YELLOW"],
      ["rojo", "RED"], ["blanco", "WHITE"], ["verde", "GREEN"], ["negro", "BLACK"]] }],
    output: "Number", colour: 160,
  }, (b) => [`color.${b.getFieldValue("C")}`, ATOM]);
  def("spike_distancia", { message0: "distancia en mm (F)", output: "Number", colour: 160,
    tooltip: "-1 si no hay nada a menos de 2000 mm" }, () => ["distance_sensor.distance(port.F)", ATOM]);
  def("spike_tocando", { message0: "¿tope presionado? (B)", output: "Boolean", colour: 160 },
    () => ["force_sensor.pressed(port.B)", ATOM]);
  def("spike_giro", { message0: "giro (yaw, décimas de grado)", output: "Number", colour: 160 },
    () => ["motion_sensor.tilt_angles()[0]", ATOM]);

  // ---------- tiempo y hub ----------
  def("spike_esperar", {
    message0: "esperar %1 ms", args0: [num("MS")], inputsInline: true, previousStatement: null, nextStatement: null, colour: 120,
    tooltip: "Úsalo dentro de los ciclos para que el tiempo avance",
  }, (b) => `await runloop.sleep_ms(int(${val(b, "MS", "10")}))\n`);
  def("spike_matriz", {
    message0: "mostrar en la matriz %1", args0: [{ type: "input_value", name: "TXT" }], inputsInline: true,
    previousStatement: null, nextStatement: null, colour: 290,
  }, (b) => `light_matrix.write(str(${val(b, "TXT", "''")}))\n`);
  def("spike_sonido", {
    message0: "sonido %1 Hz durante %2 ms", args0: [num("HZ"), num("MS")], inputsInline: true,
    previousStatement: null, nextStatement: null, colour: 290,
  }, (b) => `await sound.beep(int(${val(b, "HZ", "440")}), int(${val(b, "MS", "200")}))\n`);

  const n = (v) => ({ shadow: { type: "math_number", fields: { NUM: v } } });
  const toolbox = {
    kind: "categoryToolbox",
    contents: [
      { kind: "category", name: "Movimiento", colour: "210", contents: [
        { kind: "block", type: "spike_avanzar_cm", inputs: { CM: n(20), VEL: n(400) } },
        { kind: "block", type: "spike_girar" },
        { kind: "block", type: "spike_encender", inputs: { DIR: n(0), VEL: n(400) } },
        { kind: "block", type: "spike_detener" },
        { kind: "block", type: "spike_mover_grados", inputs: { GRADOS: n(360), DIR: n(0), VEL: n(400) } },
      ] },
      { kind: "category", name: "Pinza", colour: "20", contents: [{ kind: "block", type: "spike_pinza" }] },
      { kind: "category", name: "Sensores", colour: "160", contents: [
        { kind: "block", type: "spike_distancia" }, { kind: "block", type: "spike_color" },
        { kind: "block", type: "spike_color_valor" }, { kind: "block", type: "spike_tocando" },
        { kind: "block", type: "spike_giro" },
      ] },
      { kind: "category", name: "Control", colour: "120", contents: [
        { kind: "block", type: "spike_esperar", inputs: { MS: n(10) } },
        { kind: "block", type: "controls_if" },
        { kind: "block", type: "controls_if", extraState: { hasElse: true } },
        { kind: "block", type: "controls_whileUntil" },
        { kind: "block", type: "controls_repeat_ext", inputs: { TIMES: n(4) } },
        { kind: "block", type: "controls_flow_statements" },
      ] },
      { kind: "category", name: "Lógica", colour: "210", contents: [
        { kind: "block", type: "logic_compare" }, { kind: "block", type: "logic_operation" },
        { kind: "block", type: "logic_negate" }, { kind: "block", type: "logic_boolean" },
      ] },
      { kind: "category", name: "Números", colour: "230", contents: [
        { kind: "block", type: "math_number" }, { kind: "block", type: "math_arithmetic" },
      ] },
      { kind: "category", name: "Variables", colour: "330", custom: "VARIABLE" },
      { kind: "category", name: "Hub", colour: "290", contents: [
        { kind: "block", type: "spike_matriz", inputs: { TXT: { shadow: { type: "text", fields: { TEXT: "OK" } } } } },
        { kind: "block", type: "spike_sonido", inputs: { HZ: n(660), MS: n(200) } },
        { kind: "block", type: "text_print", inputs: { TEXT: { shadow: { type: "text", fields: { TEXT: "hola" } } } } },
        { kind: "block", type: "text" },
      ] },
    ],
  };

  // Programa de ejemplo en bloques: operación 1 (llevar la sección a la plataforma)
  const ejemplo = (() => {
    const cmp = (a, op, b) => ({ block: { type: "logic_compare", fields: { OP: op }, inputs: { A: { block: a }, B: b } } });
    const enc = (vel, sig) => ({ type: "spike_encender", inputs: { DIR: n(0), VEL: n(vel) }, next: sig });
    const esperar = { type: "spike_esperar", inputs: { MS: n(10) } };
    const fin = { block: { type: "spike_matriz", inputs: { TXT: { shadow: { type: "text", fields: { TEXT: "OK" } } } },
      next: { block: { type: "spike_sonido", inputs: { HZ: n(660), MS: n(200) } } } } };
    const hastaAmarillo = { block: { type: "controls_whileUntil", fields: { MODE: "UNTIL" },
      inputs: { BOOL: cmp({ type: "spike_color" }, "EQ", { block: { type: "spike_color_valor", fields: { C: "YELLOW" } } }),
        DO: { block: esperar } },
      next: { block: { type: "spike_detener", next: { block: { type: "spike_pinza", fields: { ACCION: "A" }, next: fin } } } } } };
    const hastaSeccion = { block: { type: "controls_whileUntil", fields: { MODE: "UNTIL" },
      inputs: {
        BOOL: { block: { type: "logic_operation", fields: { OP: "AND" }, inputs: {
          A: cmp({ type: "spike_distancia" }, "GT", n(0)), B: cmp({ type: "spike_distancia" }, "LT", n(25)) } } },
        DO: { block: esperar } },
      next: { block: { type: "spike_detener", next: { block: { type: "spike_pinza", fields: { ACCION: "C" },
        next: { block: enc(500, hastaAmarillo) } } } } } } };
    return { blocks: { languageVersion: 0, blocks: [{ type: "spike_main", x: 20, y: 20, inputs: { CUERPO: { block: {
      type: "spike_matriz", inputs: { TXT: { shadow: { type: "text", fields: { TEXT: "1" } } } },
      next: { block: enc(400, hastaSeccion) } } } } }] } };
  })();

  let ws = null;
  function crear(div, alCambiar) {
    ws = Blockly.inject(div, {
      toolbox, trashcan: true, renderer: "zelos", scrollbars: true,
      zoom: { controls: true, wheel: true, startScale: 0.72 }, grid: { spacing: 24, length: 2, colour: "#e5e7eb", snap: true },
    });
    Blockly.serialization.workspaces.load(ejemplo, ws);
    ws.addChangeListener((e) => { if (!e.isUiEvent) alCambiar(codigo()); });
    return ws;
  }
  function codigo() {
    if (!ws) return "";
    const tops = ws.getTopBlocks(false);
    if (!tops.some((b) => b.type === "spike_main")) return "# Agrega el bloque «al iniciar la misión»\n";
    return gen.workspaceToCode(ws).replace(/\n{3,}/g, "\n\n").trim() + "\n";
  }
  function redimensionar() { if (ws) Blockly.svgResize(ws); }
  return { crear, codigo, redimensionar };
})();
