"""
Pruebas del Challenge #5: corre los programas de la carpeta programas/ en el simulador
y comprueba que el resultado sea el esperado.

    python pruebas_c5.py          -> muestra los resultados
    python pruebas_c5.py --md     -> además guarda evidencia_c5.md
"""

import copy
import os
import sys

from spike_sim import ejecutar, escenario_por_defecto, informe_texto

AQUI = os.path.dirname(os.path.abspath(__file__))


def programa(nombre):
    with open(os.path.join(AQUI, "programas", nombre), encoding="utf-8") as f:
        return f.read()


def con_obstaculo(x, y, w=100, h=100):
    esc = escenario_por_defecto()
    esc["obstaculos"].append({"id": "prueba", "x": x, "y": y, "w": w, "h": h})
    return esc


def impresos(r):
    return [e["texto"] for e in r["eventos"] if e["tipo"] == "print"]


PRUEBAS = []


def prueba(titulo, archivo, escenario, comprobar, descripcion_escenario="Escenario por defecto"):
    PRUEBAS.append((titulo, archivo, escenario, comprobar, descripcion_escenario))


# --- sensores -------------------------------------------------------------------
prueba("Sensor de color: reconoce la marca azul", "prueba_color.py", None,
       lambda r: "Color bajo el sensor: 3" in impresos(r) and "Marca azul reconocida: zona de la sección" in impresos(r))
prueba("Sensor de fuerza: responde al contacto", "prueba_tacto.py", None,
       lambda r: "Al inicio, ¿presionado? False" in impresos(r)
       and any(t.startswith("Contacto. Fuerza:") for t in impresos(r))
       and "Después de retroceder, ¿presionado? False" in impresos(r))
prueba("Ultrasonido: sin obstáculo agregado (frena ante la sección)", "prueba_ultrasonido.py", None,
       lambda r: "Lectura inicial: 345 mm" in impresos(r) and r["resumen"]["contactos"] == 0)
prueba("Ultrasonido: obstáculo agregado en (450, 400)", "prueba_ultrasonido.py", con_obstaculo(450, 400),
       lambda r: "Lectura inicial: 80 mm" in impresos(r) and r["resumen"]["contactos"] == 0,
       "Obstáculo de 100 × 100 mm agregado con centro en (450, 400)")
prueba("Ultrasonido: el mismo obstáculo movido a (560, 400)", "prueba_ultrasonido.py", con_obstaculo(560, 400),
       lambda r: "Lectura inicial: 190 mm" in impresos(r) and r["resumen"]["contactos"] == 0,
       "El obstáculo anterior movido a (560, 400)")
prueba("Frenar a 150 mm y rodear un obstáculo agregado", "prueba_rodear_obstaculo.py", con_obstaculo(450, 400, 120, 120),
       lambda r: r["resumen"]["contactos"] == 0 and r["resumen"]["bloqueos"] == 0
       and "Llegué a la plataforma después de rodear 1 obstáculo(s)" in impresos(r),
       "Obstáculo de 120 × 120 mm agregado con centro en (450, 400)")
# --- validación y límites ---------------------------------------------------------
prueba("Instrucción no compatible", "prueba_no_compatible.py", None,
       lambda r: r["error"]["tipo"] == "codigo" and r["error"]["linea"] == 10 and r["resumen"]["tiempo_s"] == 0)
prueba("Ciclo sin fin (límite de ejecución)", "prueba_ciclo_infinito.py", None,
       lambda r: r["error"]["tipo"] == "limite" and r["error"]["linea"] == 12)
prueba("Puerto equivocado (error durante la ejecución)", "prueba_puerto_equivocado.py", None,
       lambda r: r["error"]["tipo"] == "api" and r["error"]["linea"] == 10)
# --- misión: antes y después del ajuste ---------------------------------------------
prueba("Misión inicial (antes del ajuste)", "mision_inicial.py", None,
       lambda r: r["resumen"]["logradas"] == 1)
prueba("Misión optimizada (después del ajuste)", "mision_optimizada.py", None,
       lambda r: r["resumen"]["logradas"] == 2 and r["resumen"]["contactos"] == 0 and r["resumen"]["bloqueos"] == 0)
prueba("Misión optimizada con un obstáculo en el camino a la plataforma", "mision_optimizada.py",
       con_obstaculo(950, 400),
       lambda r: r["resumen"]["contactos"] == 0 and any("me detengo antes del contacto" in t for t in impresos(r)),
       "Obstáculo de 100 × 100 mm con centro en (950, 400), entre la sección y la plataforma")
prueba("Misión inicial con el mismo obstáculo", "mision_inicial.py", con_obstaculo(950, 400),
       lambda r: r["resumen"]["contactos"] >= 1,
       "Obstáculo de 100 × 100 mm con centro en (950, 400), entre la sección y la plataforma")


def correr():
    md = ["# Evidencia de pruebas · Challenge #5", "",
          "Generado con `python pruebas_c5.py --md`. Cada prueba ejecuta un programa de la carpeta "
          "`programas/` en el simulador (`spike_sim.py`).", ""]
    resultados = {}
    aprobadas = 0
    for titulo, archivo, esc, comprobar, desc in PRUEBAS:
        r = ejecutar(programa(archivo), copy.deepcopy(esc) if esc else None)
        resultados[titulo] = r
        try:
            ok = bool(comprobar(r))
        except Exception:
            ok = False
        aprobadas += ok
        print("=" * 72)
        print(f"{'OK ' if ok else 'FALLA'}  {titulo}   [{archivo}]")
        print(f"      {desc}")
        for t in impresos(r):
            print("      print →", t)
        print("      " + informe_texto(r).replace("\n", "\n      "))
        md += [f"## {titulo}", "", f"- Programa: `programas/{archivo}`", f"- Escenario: {desc}",
               f"- ¿Resultado esperado? **{'Sí' if ok else 'NO'}**", ""]
        if impresos(r):
            md += ["Salida del programa (`print`):", "", "```"] + impresos(r) + ["```", ""]
        md += ["Resumen del simulador:", "", "```", informe_texto(r), "```", ""]
    print("=" * 72)
    print(f"{aprobadas} de {len(PRUEBAS)} pruebas dan el resultado esperado.")

    a = resultados["Misión inicial (antes del ajuste)"]["resumen"]
    b = resultados["Misión optimizada (después del ajuste)"]["resumen"]
    tabla = ["## Comparación antes / después del ajuste (mismo escenario)", "",
             "| Medida | Versión inicial | Versión ajustada |", "|---|---|---|",
             f"| Tiempo simulado | {a['tiempo_s']} s | {b['tiempo_s']} s |",
             f"| Operaciones logradas | {a['logradas']} de 2 | {b['logradas']} de 2 |",
             f"| Contactos con obstáculos o bordes | {a['contactos']} | {b['contactos']} |",
             f"| Bloqueos de motores (errores de alineación) | {a['bloqueos']} | {b['bloqueos']} |",
             f"| Toques con componentes | {a['toques_componentes']} | {b['toques_componentes']} |", ""]
    print("\n".join(tabla))
    md = md[:4] + tabla + md[4:]
    if "--md" in sys.argv:
        with open(os.path.join(AQUI, "evidencia_c5.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(md))
        print("Evidencia guardada en evidencia_c5.md")
    return aprobadas == len(PRUEBAS)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(0 if correr() else 1)
