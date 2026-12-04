# Evidencia de pruebas · Challenge #5

Generado con `python pruebas_c5.py --md`. Cada prueba ejecuta un programa de la carpeta `programas/` en el simulador (`spike_sim.py`).

## Comparación antes / después del ajuste (mismo escenario)

| Medida | Versión inicial | Versión ajustada |
|---|---|---|
| Tiempo simulado | 20.79 s | 12.43 s |
| Operaciones logradas | 1 de 2 | 2 de 2 |
| Contactos con obstáculos o bordes | 0 | 0 |
| Bloqueos de motores (errores de alineación) | 3 | 0 |
| Toques con componentes | 3 | 0 |

## Sensor de color: reconoce la marca azul

- Programa: `programas/prueba_color.py`
- Escenario: Escenario por defecto
- ¿Resultado esperado? **Sí**

Salida del programa (`print`):

```
Color bajo el sensor: 10
Color bajo el sensor: 3
Marca azul reconocida: zona de la sección
```

Resumen del simulador:

```
Tiempo simulado: 3.02 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: incompleta
```

## Sensor de fuerza: responde al contacto

- Programa: `programas/prueba_tacto.py`
- Escenario: Escenario por defecto
- ¿Resultado esperado? **Sí**

Salida del programa (`print`):

```
Al inicio, ¿presionado? False
Contacto. Fuerza: 60 dN
Después de retroceder, ¿presionado? False
```

Resumen del simulador:

```
Tiempo simulado: 3.2 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: incompleta
```

## Ultrasonido: sin obstáculo agregado (frena ante la sección)

- Programa: `programas/prueba_ultrasonido.py`
- Escenario: Escenario por defecto
- ¿Resultado esperado? **Sí**

Salida del programa (`print`):

```
Lectura inicial: 345 mm
Frené a 99 mm después de recorrer 246 mm
```

Resumen del simulador:

```
Tiempo simulado: 1.26 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: incompleta
```

## Ultrasonido: obstáculo agregado en (450, 400)

- Programa: `programas/prueba_ultrasonido.py`
- Escenario: Obstáculo de 100 × 100 mm agregado con centro en (450, 400)
- ¿Resultado esperado? **Sí**

Salida del programa (`print`):

```
Lectura inicial: 80 mm
Frené a 80 mm después de recorrer 0 mm
```

Resumen del simulador:

```
Tiempo simulado: 0.0 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: incompleta
```

## Ultrasonido: el mismo obstáculo movido a (560, 400)

- Programa: `programas/prueba_ultrasonido.py`
- Escenario: El obstáculo anterior movido a (560, 400)
- ¿Resultado esperado? **Sí**

Salida del programa (`print`):

```
Lectura inicial: 190 mm
Frené a 98 mm después de recorrer 92 mm
```

Resumen del simulador:

```
Tiempo simulado: 0.47 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: incompleta
```

## Frenar a 150 mm y rodear un obstáculo agregado

- Programa: `programas/prueba_rodear_obstaculo.py`
- Escenario: Obstáculo de 120 × 120 mm agregado con centro en (450, 400)
- ¿Resultado esperado? **Sí**

Salida del programa (`print`):

```
Obstáculo a 70 mm: lo rodeo
Llegué a la plataforma después de rodear 1 obstáculo(s)
```

Resumen del simulador:

```
Tiempo simulado: 9.16 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: incompleta
```

## Instrucción no compatible

- Programa: `programas/prueba_no_compatible.py`
- Escenario: Escenario por defecto
- ¿Resultado esperado? **Sí**

Resumen del simulador:

```
Tiempo simulado: 0.0 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: error
Código rechazado en la línea 10: llamada no compatible con este simulador: motor_pair.fly(). No se ejecutó nada.
```

## Ciclo sin fin (límite de ejecución)

- Programa: `programas/prueba_ciclo_infinito.py`
- Escenario: Escenario por defecto
- ¿Resultado esperado? **Sí**

Resumen del simulador:

```
Tiempo simulado: 0.0 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: error
Ejecución detenida en la línea 12: se ejecutaron 20000 líneas seguidas sin que avance el tiempo: posible ciclo infinito (dentro del ciclo usa await, por ejemplo await runloop.sleep_ms(10)).
```

## Puerto equivocado (error durante la ejecución)

- Programa: `programas/prueba_puerto_equivocado.py`
- Escenario: Escenario por defecto
- ¿Resultado esperado? **Sí**

Resumen del simulador:

```
Tiempo simulado: 0.56 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: error
Ejecución detenida en la línea 10: color_sensor.color: en el puerto F está el sensor de distancia (al frente), no un sensor/motor de tipo «color».
```

## Misión inicial (antes del ajuste)

- Programa: `programas/mision_inicial.py`
- Escenario: Escenario por defecto
- ¿Resultado esperado? **Sí**

Salida del programa (`print`):

```
Distancia al llegar a la sección: 3 mm
Color al soltar la sección: 10
¿Tocando la punta? False
```

Resumen del simulador:

```
Tiempo simulado: 20.79 s
Operación 1 (sección integrada): sí, a los 7.58 s
Operación 2 (punta colocada): no
Operaciones logradas: 1 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 3
Estado: incompleta
```

## Misión optimizada (después del ajuste)

- Programa: `programas/mision_optimizada.py`
- Escenario: Escenario por defecto
- ¿Resultado esperado? **Sí**

Resumen del simulador:

```
Tiempo simulado: 12.43 s
Operación 1 (sección integrada): sí, a los 4.49 s
Operación 2 (punta colocada): sí, a los 12.03 s
Operaciones logradas: 2 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: completada
```

## Misión optimizada con un obstáculo en el camino a la plataforma

- Programa: `programas/mision_optimizada.py`
- Escenario: Obstáculo de 100 × 100 mm con centro en (950, 400), entre la sección y la plataforma
- ¿Resultado esperado? **Sí**

Salida del programa (`print`):

```
Obstáculo a 98 mm: me detengo antes del contacto
```

Resumen del simulador:

```
Tiempo simulado: 3.03 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 0
Bloqueos de motores (errores de alineación): 0
Estado: incompleta
```

## Misión inicial con el mismo obstáculo

- Programa: `programas/mision_inicial.py`
- Escenario: Obstáculo de 100 × 100 mm con centro en (950, 400), entre la sección y la plataforma
- ¿Resultado esperado? **Sí**

Salida del programa (`print`):

```
Distancia al llegar a la sección: 3 mm
Color al soltar la sección: 10
¿Tocando la punta? False
```

Resumen del simulador:

```
Tiempo simulado: 19.77 s
Operación 1 (sección integrada): no
Operación 2 (punta colocada): no
Operaciones logradas: 0 de 2
Contactos con obstáculos o bordes: 2
Bloqueos de motores (errores de alineación): 3
Estado: incompleta
```
