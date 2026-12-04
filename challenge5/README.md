# Challenge #5 · Simulador virtual de LEGO SPIKE Prime (ensamblaje del cohete)

Amplía el simulador del Challenge #4 (carpeta superior). Recibe programas Python con la sintaxis de
SPIKE Prime (`async def main()`, `await`, `runloop.run(main())`), los valida con `ast`, los ejecuta en
un robot virtual con tres sensores y muestra el recorrido en un escenario 2D configurable.

**Versión web:** https://jesy05.github.io/simulador-estacion-espacial/challenge5/

## Archivos

| Archivo | Qué contiene |
|---|---|
| `spike_sim.py` | **Motor del simulador.** Escenario, física del robot, sensores, API de SPIKE Prime simulada, validación con `ast`, límites de ejecución. Funciona en consola y en el navegador. |
| `bloques.js` | Bloques de SPIKE Prime (Blockly) y su generador de Python. |
| `index.html`, `app.js`, `estilos.css` | Interfaz web: escenario editable, editor de Python, reproducción del recorrido, sensores en vivo, registro y lecturas. |
| `programas/mision_optimizada.py` | **Programa de ejemplo de la misión** (versión ajustada), listo para ejecutar. |
| `programas/mision_inicial.py` | Versión inicial de la misión, para comparar antes y después del ajuste. |
| `programas/prueba_*.py` | Pruebas de color, fuerza, ultrasonido, instrucción no compatible, ciclo sin fin y puerto equivocado. |
| `pruebas_c5.py` | Corre todas las pruebas y genera `evidencia_c5.md`. |
| `INFORME.md` | Informe breve: elementos reutilizados, IA, prompt, ajuste validado y resultados. |

## Cómo ejecutarlo

**En el navegador** (recomendado): abre el enlace de arriba. La primera vez tarda unos segundos en cargar
Python. También funciona en local:

```
cd simulador-estacion-espacial
python -m http.server 8000
```
y abre `http://localhost:8000/challenge5/`.

1. Elige un programa en la lista de arriba del editor, o escribe o pega el tuyo. También puedes
   programar con **🧩 Bloques** (Blockly): hay bloques de movimiento, pinza, los tres sensores,
   esperar, matriz de luces y sonido, más `si`, `repetir mientras/hasta`, variables y operaciones.
   Los bloques generan el Python de SPIKE Prime que se ve en la pestaña **🐍 Python**, y ese código
   pasa por la misma validación con `ast` y el mismo simulador.
2. Configura el escenario:
   - **＋ Obstáculo** agrega uno.
   - Arrastra los obstáculos o el robot para moverlos.
   - Selecciona un obstáculo y pulsa **🗑** o <kbd>Supr</kbd> para borrarlo.
   - **⟲ ⟳** gira la salida del robot.
   - **↺ Escenario por defecto** vuelve a la configuración inicial.

   La configuración se guarda y se repite en cada prueba.
3. **▶ Ejecutar** corre el programa y reproduce el recorrido. **■ Detener** lo para. **↺ Reiniciar robot**
   vuelve a la salida con el mismo escenario.
4. Mientras corre se ven:
   - la línea en ejecución;
   - las lecturas de los sensores, con su puerto;
   - el tiempo simulado;
   - las operaciones logradas;
   - el registro de eventos y la tabla de lecturas que pidió el programa.

   Con el robot quieto, el panel de sensores muestra la lectura **en vivo**: al mover un obstáculo, cambia
   la distancia.

**En consola** (sin interfaz):
```
cd challenge5
python spike_sim.py programas/mision_optimizada.py
python pruebas_c5.py --md
```

## Robot virtual

Base motriz de SPIKE Prime: ruedas de 56 mm (175,9 mm por vuelta), 112 mm entre ruedas. Girar
90° en el lugar equivale a 180° de rueda con dirección ±100.

| Puerto | Dispositivo | Ubicación |
|---|---|---|
| A | Motor de la pinza (manipulador) | Al frente. 0° = abierta; ≥ 60° = cerrada (máx. 90°) |
| B | Sensor de fuerza | Tope frontal, 60 mm de ancho |
| C | Motor izquierdo | Rueda izquierda |
| D | Motor derecho | Rueda derecha |
| E | Sensor de color | Abajo, 90 mm delante del eje, mira al suelo |
| F | Sensor de distancia | Al frente, mira hacia adelante (cono de ±8°) |

**Sensores**

- **Color (E):** devuelve el color de la marca del suelo bajo el sensor, con los valores del
  módulo `color` (`color.BLUE` = 3, `color.YELLOW` = 7, `color.RED` = 9, `color.WHITE` = 10…).
- **Fuerza (B):** `pressed` es `True` cuando el tope toca un obstáculo, un borde o un componente.
  `force` da 60 dN si el robot empuja y 25 dN si solo toca.
  Los obstáculos son sólidos: el robot no los atraviesa. Si queda trabado 1 s, el movimiento se da por
  terminado y se cuenta un bloqueo.
- **Distancia (F):** milímetros hasta el objeto más cercano dentro del cono frontal.
  **Si no hay nada a menos de 2000 mm, devuelve `-1`**, igual que el sensor real. Ve obstáculos, bordes
  y componentes libres. No ve el componente que lleva la pinza, porque va montado más abajo.

**Misión.** Hay dos operaciones verificables:

1. **Integrar la sección:** soltar la sección (azul) dentro de la plataforma amarilla.
2. **Colocar la punta:** soltar la punta (roja) dentro de la plataforma, a 160 mm o menos de la
   sección ya integrada.

La pinza sujeta un componente si se cierra con su centro hasta 75 mm delante del robot.

## Subconjunto de Python admitido

**Estructura:**

- `async def main()` y `runloop.run(main())`.
- Funciones propias con `def` o `async def`.
- Variables, `if`/`elif`/`else`, `while`, `for … in range(...)`, `break`, `continue`, `return`.
- Operadores aritméticos, de comparación y lógicos.
- Listas y tuplas, `print`.
- Integradas: `range`, `len`, `abs`, `min`, `max`, `round`, `int`, `float`, `str`, `bool`, `list`,
  `tuple`, `enumerate`, `sum`.

**Importaciones:**

- `from hub import port, light_matrix, sound, motion_sensor`
- `import motor_pair, motor, runloop, color_sensor, distance_sensor, force_sensor, color, math`

**Llamadas de SPIKE Prime admitidas** (las marcadas con *await* se escriben con `await`):

| Módulo | Llamadas |
|---|---|
| `motor_pair` | `pair(par, puerto_izq, puerto_der)`, `unpair(par)`, `move(par, dirección, velocity=)`, `move_tank(par, vel_izq, vel_der)`, `stop(par)`, *await* `move_for_degrees(par, grados, dirección, velocity=)`, *await* `move_tank_for_degrees(par, grados, vel_izq, vel_der)`, *await* `move_for_time(par, ms, dirección, velocity=)`, *await* `move_tank_for_time(par, ms, vel_izq, vel_der)`. Constantes `PAIR_1`, `PAIR_2`, `PAIR_3` |
| `motor` (pinza en A; C y D solo lectura) | `run(puerto, vel)`, `stop(puerto)`, *await* `run_for_degrees(puerto, grados, vel)`, *await* `run_to_absolute_position(puerto, posición, vel)`, *await* `run_for_time(puerto, ms, vel)`, `relative_position(puerto)`, `absolute_position(puerto)`, `reset_relative_position(puerto, valor)`, `velocity(puerto)` |
| `color_sensor` | `color(puerto)`, `reflection(puerto)` |
| `distance_sensor` | `distance(puerto)` → mm o `-1` |
| `force_sensor` | `pressed(puerto)`, `force(puerto)`, `raw(puerto)` |
| `light_matrix` | `write(texto)`, `clear()` (con o sin `await`) |
| `sound` | *await* `beep(frecuencia, duración_ms)` |
| `motion_sensor` | `tilt_angles()` → (yaw, pitch, roll) en décimas de grado, `reset_yaw(ángulo)` |
| `runloop` | `run(main())`, *await* `sleep_ms(ms)` |
| `math` | `sqrt`, `sin`, `cos`, `tan`, `atan2`, `radians`, `degrees`, `floor`, `ceil`, `fabs`, `hypot`, `pi`, `e` |

**Validación y errores.** Todo el programa se revisa con `ast` **antes** de ejecutar nada; un error
detiene todo e indica la línea. Se rechaza:

- un módulo o llamada que no está en la tabla (`motor_pair.fly`) o la API antigua (`from spike import …`);
- una cantidad de argumentos incorrecta o un argumento con nombre no admitido;
- una llamada asíncrona sin `await`, o `await` delante de una llamada que termina enseguida;
- `await` fuera de `async def`;
- clases, `lambda`, `try`, `with` y comprensiones;
- nombres o atributos internos (`__…`);
- un programa sin `runloop.run(...)`.

Durante la ejecución se informa la línea de:

- un uso incorrecto de la API (por ejemplo, pedir el color al puerto F o mover sin `motor_pair.pair`);
- un error de Python (`NameError`, `ZeroDivisionError`…).

**Límites de ejecución:**

- 20 000 líneas seguidas sin que avance el tiempo (un ciclo sin `await`);
- 2 000 000 de líneas en total;
- 240 s de tiempo simulado.
