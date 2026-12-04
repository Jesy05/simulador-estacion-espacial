# Informe breve · Challenge #5: Ensamblaje autónomo del cohete

**Equipo:** _(nombres del equipo)_
**Simulador:** https://jesy05.github.io/simulador-estacion-espacial/challenge5/ · código en la carpeta
`challenge5/` del repositorio `simulador-estacion-espacial`.

## 1. Elementos reutilizados del Challenge #4

| Elemento del Challenge #4 | Cómo se adaptó para SPIKE Prime |
|---|---|
| **Validación del código con `ast` antes de ejecutar**, informando la línea (`validar_codigo` en `simulador.py`) | `validar_programa` en `spike_sim.py` hace lo mismo, pero el subconjunto es más grande: admite `async def`, `await`, variables, condicionales y ciclos. Revisa que cada llamada exista en la tabla de la API de SPIKE Prime, que tenga la cantidad correcta de argumentos y que las llamadas que tardan lleven `await`. |
| **`ErrorDeCodigo`** (la clase de error con línea y motivo) | Se importa directamente desde `simulador.py`; no se volvió a escribir. |
| **Modelo del mapa** (cuadrícula 5 × 5 con obstáculos y la regla de «no salir del mapa ni atravesar obstáculos») | Ahora es un campo continuo de 1800 × 1000 mm con bordes, obstáculos rectangulares que se pueden agregar, mover y borrar, zonas, marcas de color y componentes. La regla se mantiene: el robot no atraviesa bordes ni obstáculos. |
| **Estado del robot** (posición, módulo a bordo, registro de acciones) | El estado guarda además la orientación, los encoders de los motores, el ángulo de la pinza, el componente sujeto y el tiempo simulado. El registro de acciones pasó a ser un registro de eventos con tiempo y línea. |
| **Resultados distinguibles** (completada, incompleta, detenida por error) | Se conservan: misión completada (2 operaciones), programa terminado sin completar, y error (código rechazado o ejecución detenida), cada uno con su color. |
| **Interfaz web con Python en el navegador (Pyodide)** | La misma técnica: la página descarga los archivos `.py` del repositorio y los ejecuta con Python 3, así la lógica no está duplicada en JavaScript. |

## 2. Inteligencia artificial utilizada

- **Herramienta:** Claude (Anthropic), como asistente de programación.
- **Prompt relevante:**
  > Partiendo del simulador del Challenge #4 (que valida con ast llamadas a mover, recoger y entregar),
  > ayúdame a convertirlo en un simulador virtual de LEGO SPIKE Prime. Debe aceptar programas Python con
  > la sintaxis de SPIKE 3 (async def main, await, runloop.run(main())), con variables, condicionales y
  > ciclos; simular el par de motores, un motor para la pinza y los sensores de color, fuerza y
  > distancia; mostrar un escenario 2D donde se puedan agregar, mover y borrar obstáculos; y validar
  > las llamadas admitidas informando la línea. Incluye un límite para los ciclos que no terminan.
- **Cómo trabajamos:** primero se generó el motor (`spike_sim.py`) y lo probamos en consola con
  programas pequeños para cada sensor. Después se armó la interfaz web y se comparó la misión
  inicial con la ajustada.

## 3. Ajuste validado por el equipo

**Límite de ciclos.** La primera versión cortaba el programa después de 300 000 líneas ejecutadas. En
consola funcionaba, pero en el navegador la prueba del ciclo sin fin tardaba más de 45 segundos en
detenerse, porque cada vuelta del ciclo leía el sensor de distancia. Lo cambiamos por **20 000 líneas
seguidas sin que avance el tiempo simulado**. Un ciclo que olvida el `await` se detiene en unos 3 s.
Los ciclos largos que sí esperan con `await runloop.sleep_ms(...)` siguen funcionando, porque cada
espera reinicia el contador. Volvimos a correr las 12 pruebas y todas dieron el resultado esperado.

**Ajuste de la misión (antes → después).** La versión inicial avanzaba distancias medidas a ojo, con
grados fijos y a velocidad baja. La versión ajustada usa los sensores para decidir:

- **Distancia (F):** se acerca rápido, baja la velocidad a 150 mm y frena a menos de 25 mm de la
  sección, sin tocarla. Además vigila obstáculos en el camino y frena antes del contacto.
- **Color (E):** confirma que lo que tiene enfrente está sobre la marca azul de la sección. Suelta
  cada pieza al entrar en la plataforma amarilla y baja la velocidad sobre la marca roja.
- **Fuerza (B):** cierra la pinza sobre la punta en el momento en que el tope la toca.

## 4. Resultados de las pruebas

Todas las pruebas se corren con `python pruebas_c5.py --md`, que genera `evidencia_c5.md` con la salida
completa. **12 de 12** dan el resultado esperado.

| Prueba | Resultado observado |
|---|---|
| Color: reconocer la marca azul | Lee blanco (10) y luego azul (3); el programa escribe «AZUL» y se detiene. |
| Fuerza: reacción al contacto | Antes del contacto, `pressed` es `False`. Al tocar la sección, 60 dN. Al retroceder, `False` otra vez. |
| Distancia: sin obstáculo agregado | Lectura inicial 345 mm (hasta la sección); frena a 99 mm, sin contacto. |
| Distancia: obstáculo agregado en (450, 400) | Lectura inicial **80 mm**; frena sin moverse. |
| Distancia: el mismo obstáculo movido a (560, 400) | Lectura inicial **190 mm**; avanza 92 mm y frena a 98 mm. La lectura cambia al mover el obstáculo. |
| Instrucción no compatible (`motor_pair.fly`) | «Código rechazado en la línea 10: llamada no compatible con este simulador: motor_pair.fly()». No se ejecuta nada. |
| Ciclo sin fin (sin `await`) | «Ejecución detenida en la línea 12: se ejecutaron 20000 líneas seguidas sin que avance el tiempo…» |
| Puerto equivocado (`color_sensor.color(port.F)`) | «Ejecución detenida en la línea 10: en el puerto F está el sensor de distancia…» |

**Comparación de la misión, mismo escenario (por defecto):**

| Medida | Versión inicial | Versión ajustada |
|---|---|---|
| Tiempo simulado | 20,79 s | **12,43 s** |
| Operaciones logradas | 1 de 2 | **2 de 2** |
| Contactos con obstáculos o bordes | 0 | 0 |
| Bloqueos de motores (errores de alineación) | 3 | **0** |
| Toques con componentes | 3 | **0** |

La versión inicial llega a la sección empujándola (el motor se traba), suelta la sección por dentro
de la plataforma por poco, y en la segunda parte se queda corta: cierra la pinza sin tener la punta
al alcance. La versión ajustada no toca nada que no deba y completa las dos operaciones en un 40 %
menos de tiempo.

**Con un obstáculo agregado entre la sección y la plataforma** (centro en (950, 400)):

| Medida | Versión inicial | Versión ajustada |
|---|---|---|
| Contactos con obstáculos | 2 | **0** |
| Bloqueos de motores | 3 | 0 |
| Comportamiento | Choca y sigue con distancias fijas | Ve el obstáculo a 98 mm, escribe «!» y se detiene antes del contacto |

## 5. Video de demostración (guion sugerido)

1. Abrir el simulador, cargar «Misión · versión ajustada» y mostrar el código: `async def main()`, `await`
   y los tres sensores.
2. Agregar un obstáculo con **＋ Obstáculo**, arrastrarlo delante del robot y mostrar cómo cambia la
   lectura de distancia en el panel de sensores. Moverlo y ver que la lectura cambia otra vez. Borrarlo.
3. Ejecutar «Prueba · sensor de color», «Prueba · sensor de fuerza» y «Prueba · sensor de distancia»
   y mostrar las lecturas en el panel y en la tabla de lecturas.
4. Ejecutar «Prueba · instrucción no compatible» para mostrar el error con la línea.
5. Ejecutar la misión ajustada completa: se ven las dos operaciones marcadas con ✔, el tiempo
   simulado y el resumen final.
