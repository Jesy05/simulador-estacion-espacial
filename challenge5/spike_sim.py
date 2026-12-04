"""
Simulador virtual de LEGO SPIKE Prime — Challenge #5 (Ensamblaje autónomo del cohete).

Amplía el simulador del Challenge #4 (../simulador.py):
  * Reutiliza ErrorDeCodigo y la idea de VALIDAR TODO EL CÓDIGO CON ast ANTES DE EJECUTAR,
    informando la línea.
  * Reutiliza el modelo de mapa (posiciones, obstáculos, "dentro del mapa") y el estado del
    robot (posición, registro de acciones, módulo a bordo), ahora en un campo continuo en mm,
    con orientación, componentes del cohete y sensores.

Este archivo no tiene interfaz: recibe un programa Python con la sintaxis de SPIKE Prime y un
escenario, lo ejecuta en un robot virtual y devuelve el resultado (recorrido, lecturas de
sensores, operaciones logradas, errores). Lo usan la página web (con Pyodide) y las pruebas.

Uso en consola:
    python spike_sim.py programas/mision_optimizada.py
"""

import ast
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
try:
    from simulador import ErrorDeCodigo          # reutilizado del Challenge #4
except ImportError:                              # en el navegador se carga el mismo archivo
    class ErrorDeCodigo(Exception):
        def __init__(self, linea, motivo):
            super().__init__(f"Línea {linea}: {motivo}")
            self.linea, self.motivo = linea, motivo

# ============================================================================
# Constantes del robot virtual (base motriz de SPIKE Prime)
# ============================================================================
DT = 0.01                       # paso de simulación: 10 ms
DIAMETRO_RUEDA = 56.0           # mm
MM_POR_GRADO = math.pi * DIAMETRO_RUEDA / 360.0   # ≈ 0.4887 mm por grado de rueda
TROCHA = 112.0                  # distancia entre ruedas (mm)
VEL_MAX = 1100                  # °/s
# Cuerpo del robot en coordenadas locales (mm). x hacia adelante, y hacia la derecha.
# El origen es el punto medio entre las ruedas.
FRENTE, ATRAS, MEDIO_ANCHO = 100.0, 60.0, 65.0
SENSOR_COLOR = (90.0, 0.0)      # mira al suelo, al frente
SENSOR_DISTANCIA = (100.0, 0.0) # al frente, mirando hacia adelante
ALCANCE_DISTANCIA = 2000        # mm; si no hay nada más cerca, la lectura es -1
TOPE = (FRENTE, FRENTE + 4.0, -30.0, 30.0)    # zona del sensor de fuerza (x0, x1, y0, y1)
ZONA_AGARRE = (FRENTE, FRENTE + 75.0, -50.0, 50.0)
HOLGURA_CARGA = 6.0             # un componente sujeto queda 6 mm delante del frente del robot
PINZA_CERRADA, PINZA_ABIERTA, PINZA_MAX = 60, 30, 90   # ángulos del motor A

# Puertos virtuales del hub
PUERTOS = {
    "A": "motor de la pinza (manipulador)",
    "B": "sensor de fuerza (tope frontal)",
    "C": "motor izquierdo",
    "D": "motor derecho",
    "E": "sensor de color (abajo, al frente)",
    "F": "sensor de distancia (al frente)",
}
TIPO_PUERTO = {"A": "motor", "B": "fuerza", "C": "motor", "D": "motor", "E": "color", "F": "distancia"}

# Límites de ejecución
LIMITE_TIEMPO_S = 240           # tiempo simulado máximo
LIMITE_SIN_AVANCE = 20_000      # líneas seguidas sin que avance el tiempo (ciclo sin await)
LIMITE_LINEAS = 2_000_000       # líneas de Python en total
CADA_CUADRO = 5                 # se guarda un cuadro de animación cada 5 pasos (50 ms)

# ============================================================================
# Colores (mismos valores que el módulo color de SPIKE Prime)
# ============================================================================
COLORES = {"BLACK": 0, "MAGENTA": 1, "PURPLE": 2, "BLUE": 3, "AZURE": 4, "TURQUOISE": 5,
           "GREEN": 6, "YELLOW": 7, "ORANGE": 8, "RED": 9, "WHITE": 10, "UNKNOWN": -1}
NOMBRE_COLOR = {v: k for k, v in COLORES.items()}
REFLEXION = {"WHITE": 95, "YELLOW": 80, "AZURE": 70, "GREEN": 45, "ORANGE": 55, "RED": 45,
             "BLUE": 30, "MAGENTA": 40, "PURPLE": 30, "TURQUOISE": 50, "BLACK": 6, "UNKNOWN": 0}


# ============================================================================
# Escenario por defecto (todas las medidas en mm; x hacia la derecha, y hacia abajo)
# ============================================================================
def escenario_por_defecto():
    return {
        "campo": {"ancho": 1800, "alto": 1000},
        "salida": {"x": 60, "y": 290, "w": 300, "h": 220},
        "robot": {"x": 220, "y": 400, "rumbo": 0},          # rumbo 0 = mirando al este
        "zonas": [
            {"id": "plataforma", "nombre": "Plataforma de ensamblaje", "color": "YELLOW",
             "x": 1100, "y": 250, "w": 300, "h": 300},
        ],
        "marcas": [
            {"nombre": "Marca de la punta", "color": "RED", "x": 1100, "y": 700, "w": 100, "h": 40},
            {"nombre": "Marca de la sección", "color": "BLUE", "x": 605, "y": 365, "w": 60, "h": 70},
        ],
        "componentes": [
            {"id": "seccion", "nombre": "Sección del cohete", "color": "#3b82f6", "x": 700, "y": 400, "w": 70, "h": 70},
            {"id": "punta", "nombre": "Punta del cohete", "color": "#ef4444", "x": 1150, "y": 850, "w": 50, "h": 50},
        ],
        "obstaculos": [
            {"id": "o1", "x": 480, "y": 820, "w": 160, "h": 100},
        ],
    }


# ============================================================================
# Geometría
# ============================================================================
def rect_de(obj):
    """(x0, y0, x1, y1) de un objeto con centro (x, y) y tamaño (w, h) — componentes y obstáculos."""
    return (obj["x"] - obj["w"] / 2, obj["y"] - obj["h"] / 2, obj["x"] + obj["w"] / 2, obj["y"] + obj["h"] / 2)


def rect_esquina(obj):
    """(x0, y0, x1, y1) de un objeto con esquina (x, y) — zonas, marcas y salida."""
    return (obj["x"], obj["y"], obj["x"] + obj["w"], obj["y"] + obj["h"])


def a_mundo(x, y, rumbo, lx, ly):
    c, s = math.cos(rumbo), math.sin(rumbo)
    return x + lx * c - ly * s, y + lx * s + ly * c


def poligono(x, y, rumbo, x0, x1, y0, y1):
    return [a_mundo(x, y, rumbo, lx, ly) for lx, ly in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def se_cruzan(poli, rect):
    """Teorema del eje separador entre un rectángulo girado (4 puntos) y uno alineado."""
    rx0, ry0, rx1, ry1 = rect
    otro = [(rx0, ry0), (rx1, ry0), (rx1, ry1), (rx0, ry1)]
    for forma in (poli, otro):
        for i in range(4):
            ax, ay = forma[i]
            bx, by = forma[(i + 1) % 4]
            nx, ny = -(by - ay), bx - ax
            p1 = [nx * px + ny * py for px, py in poli]
            p2 = [nx * px + ny * py for px, py in otro]
            if max(p1) < min(p2) or max(p2) < min(p1):
                return False
    return True


def rayo_rect(ox, oy, dx, dy, rect):
    """Distancia a la que el rayo (origen, dirección unitaria) toca el rectángulo, o None."""
    x0, y0, x1, y1 = rect
    tmin, tmax = -1e9, 1e9
    for o, d, a, b in ((ox, dx, x0, x1), (oy, dy, y0, y1)):
        if abs(d) < 1e-12:
            if o < a or o > b:
                return None
        else:
            t1, t2 = (a - o) / d, (b - o) / d
            tmin, tmax = max(tmin, min(t1, t2)), min(tmax, max(t1, t2))
    if tmax < max(tmin, 0):
        return None
    return max(tmin, 0)


def dentro(px, py, rect):
    return rect[0] <= px <= rect[2] and rect[1] <= py <= rect[3]


# ============================================================================
# Errores
# ============================================================================
class ErrorSpike(Exception):
    """Uso incorrecto de la API simulada (puerto equivocado, par sin configurar…)."""


class LimiteEjecucion(Exception):
    """El programa superó el tiempo simulado o la cantidad de líneas permitidas."""


# ============================================================================
# Mundo y robot
# ============================================================================
class Mundo:
    def __init__(self, escenario):
        self.esc = json.loads(json.dumps(escenario))     # copia
        ancho, alto = self.esc["campo"]["ancho"], self.esc["campo"]["alto"]
        g = 40  # paredes del campo
        self.paredes = [(-g, -g, ancho + g, 0), (-g, alto, ancho + g, alto + g),
                        (-g, 0, 0, alto), (ancho, 0, ancho + g, alto)]
        r = self.esc["robot"]
        self.x, self.y = float(r["x"]), float(r["y"])
        self.rumbo = math.radians(r.get("rumbo", 0))
        self.rumbo_inicial = self.rumbo
        self.t = 0.0
        self.pasos = 0
        # motores
        self.par = None                      # (puerto izquierdo, puerto derecho)
        self.vel_izq = self.vel_der = 0.0    # °/s
        self.enc = {"C": 0.0, "D": 0.0, "A": 0.0}
        self.pinza = 0.0                      # ángulo del motor A (0 = abierta)
        self.vel_pinza = 0.0
        self.yaw_offset = 0.0
        # componentes
        self.componentes = {c["id"]: dict(c) for c in self.esc["componentes"]}
        self.sujeto = None
        self.operaciones = {"seccion": None, "punta": None}
        # medidas
        self.contactos = 0
        self.toques = 0
        self.bloqueos = 0
        self.en_contacto = False
        self.atascado = 0.0
        self.matriz = ""
        self.eventos = []
        self.lecturas = []
        self.cuadros = []
        self.linea = 0
        self.lineas_ejecutadas = 0
        self.lineas_sin_avance = 0
        self.min_dist_obstaculo = None

    # --- sólidos y sensores ------------------------------------------------
    def solidos(self, incluir_componentes=True):
        lista = [("pared", r) for r in self.paredes]
        lista += [("obstaculo", rect_de(o)) for o in self.esc["obstaculos"]]
        if incluir_componentes:
            lista += [("componente", rect_de(c)) for cid, c in self.componentes.items() if cid != self.sujeto]
        return lista

    def cuerpo(self, x=None, y=None, rumbo=None):
        return poligono(self.x if x is None else x, self.y if y is None else y,
                        self.rumbo if rumbo is None else rumbo, -ATRAS, FRENTE + 2, -MEDIO_ANCHO, MEDIO_ANCHO)

    def choca(self, x, y, rumbo):
        cuerpo = self.cuerpo(x, y, rumbo)
        for tipo, r in self.solidos():
            if se_cruzan(cuerpo, r):
                return tipo
        return None

    def presionado(self):
        tope = poligono(self.x, self.y, self.rumbo, TOPE[0], TOPE[1], TOPE[2], TOPE[3])
        return any(se_cruzan(tope, r) for _, r in self.solidos())

    def distancia(self):
        ox, oy = a_mundo(self.x, self.y, self.rumbo, *SENSOR_DISTANCIA)
        mejor = None
        for desvio in (-8, 0, 8):                      # cono frontal de ±8°
            ang = self.rumbo + math.radians(desvio)
            dx, dy = math.cos(ang), math.sin(ang)
            for _, r in self.solidos():
                d = rayo_rect(ox, oy, dx, dy, r)
                if d is not None and (mejor is None or d < mejor):
                    mejor = d
        if mejor is None or mejor > ALCANCE_DISTANCIA:
            return -1
        return int(round(mejor))

    def color(self):
        px, py = a_mundo(self.x, self.y, self.rumbo, *SENSOR_COLOR)
        ancho, alto = self.esc["campo"]["ancho"], self.esc["campo"]["alto"]
        if not (0 <= px <= ancho and 0 <= py <= alto):
            return "BLACK"
        for m in list(self.esc["marcas"]) + list(self.esc["zonas"]):
            if dentro(px, py, rect_esquina(m)):
                return m["color"]
        return "WHITE"

    def yaw(self):
        """Ángulo de giro en décimas de grado, positivo al girar a la izquierda (como el hub)."""
        grados = -math.degrees(self.rumbo - self.rumbo_inicial) - self.yaw_offset
        grados = (grados + 180) % 360 - 180
        return int(round(grados * 10))

    # --- paso de física ------------------------------------------------------
    def paso(self):
        if self.t >= LIMITE_TIEMPO_S:
            raise LimiteEjecucion(f"se alcanzó el límite de {LIMITE_TIEMPO_S} s de tiempo simulado")
        vl, vr = self.vel_izq * MM_POR_GRADO, self.vel_der * MM_POR_GRADO
        v = (vl + vr) / 2
        w = (vl - vr) / TROCHA                     # rad/s, positivo = gira a la derecha (pantalla)
        nr = self.rumbo + w * DT
        nx = self.x + v * math.cos(self.rumbo + w * DT / 2) * DT
        ny = self.y + v * math.sin(self.rumbo + w * DT / 2) * DT
        movio = False
        if vl or vr:
            tipo = self.choca(nx, ny, nr)
            if tipo is None:
                self.x, self.y, self.rumbo = nx, ny, nr
                self.enc["C"] += self.vel_izq * DT
                self.enc["D"] += self.vel_der * DT
                movio = True
                self.atascado = 0.0
                self.en_contacto = False
            else:
                self.atascado += DT
                if not self.en_contacto:
                    self.en_contacto = True
                    if tipo == "componente":
                        self.toques += 1
                    else:
                        self.contactos += 1
                        self.evento("contacto", f"Contacto con {'el borde del campo' if tipo == 'pared' else 'un obstáculo'}")
        # pinza (motor A)
        if self.vel_pinza:
            nuevo = min(PINZA_MAX, max(0.0, self.pinza + self.vel_pinza * DT))
            antes = self.pinza
            self.enc["A"] += nuevo - self.pinza
            self.pinza = nuevo
            self._revisar_pinza(antes)
        if self.sujeto:
            self._llevar_carga()
        self.t += DT
        self.pasos += 1
        self.lineas_sin_avance = 0
        if self.pasos % CADA_CUADRO == 0:
            self.cuadro()
        return movio

    def _llevar_carga(self):
        c = self.componentes[self.sujeto]
        c["x"], c["y"] = a_mundo(self.x, self.y, self.rumbo, FRENTE + HOLGURA_CARGA + c["w"] / 2, 0)

    def _revisar_pinza(self, antes):
        if antes < PINZA_CERRADA <= self.pinza and not self.sujeto:
            zona = poligono(self.x, self.y, self.rumbo, *ZONA_AGARRE[:2], *ZONA_AGARRE[2:])
            for cid, c in self.componentes.items():
                if se_cruzan(zona, (c["x"] - 1, c["y"] - 1, c["x"] + 1, c["y"] + 1)) and not self._entregado(cid):
                    self.sujeto = cid
                    self._llevar_carga()
                    self.evento("pinza", f"La pinza sujeta: {c['nombre']}")
                    break
            else:
                self.evento("pinza", "La pinza se cerró, pero no había ningún componente al alcance")
        if antes >= PINZA_ABIERTA > self.pinza and self.sujeto:
            cid, self.sujeto = self.sujeto, None
            c = self.componentes[cid]
            self.evento("pinza", f"La pinza suelta: {c['nombre']} en ({c['x']:.0f}, {c['y']:.0f}) mm")
            self._evaluar_entrega(cid)

    def _entregado(self, cid):
        return self.operaciones.get(cid) is not None

    def _evaluar_entrega(self, cid):
        c = self.componentes[cid]
        plataforma = next(z for z in self.esc["zonas"] if z["id"] == "plataforma")
        en_zona = dentro(c["x"], c["y"], rect_esquina(plataforma))
        if cid == "seccion":
            if en_zona:
                self.operaciones["seccion"] = round(self.t, 2)
                self.evento("operacion", "✔ Operación 1 lograda: sección integrada en la plataforma")
            else:
                self.evento("aviso", "La sección quedó fuera de la plataforma")
        elif cid == "punta":
            s = self.componentes["seccion"]
            cerca = math.hypot(c["x"] - s["x"], c["y"] - s["y"]) <= 160
            if en_zona and self.operaciones["seccion"] is not None and cerca:
                self.operaciones["punta"] = round(self.t, 2)
                self.evento("operacion", "✔ Operación 2 lograda: punta colocada sobre la sección")
            elif en_zona and self.operaciones["seccion"] is None:
                self.evento("aviso", "La punta llegó a la plataforma, pero todavía no hay sección integrada")
            else:
                self.evento("aviso", "La punta quedó fuera de su lugar (debe quedar en la plataforma, junto a la sección)")

    # --- registro ----------------------------------------------------------
    def evento(self, tipo, texto):
        self.eventos.append({"t": round(self.t, 2), "tipo": tipo, "texto": texto, "linea": self.linea})

    def lectura(self, sensor, puerto, valor):
        self.lecturas.append({"t": round(self.t, 2), "sensor": sensor, "puerto": puerto,
                              "valor": valor, "linea": self.linea})
        if len(self.lecturas) > 4000:
            del self.lecturas[:1000]

    def cuadro(self):
        self.cuadros.append([
            round(self.t, 2), round(self.x, 1), round(self.y, 1), round(math.degrees(self.rumbo), 1),
            round(self.pinza), self.sujeto,
            {cid: [round(c["x"], 1), round(c["y"], 1)] for cid, c in self.componentes.items()},
            self.color(), self.presionado(), self.distancia(), self.matriz, self.linea,
            self.yaw(), len(self.eventos),
        ])


# ============================================================================
# API simulada de SPIKE Prime (subconjunto documentado)
# ============================================================================
class _Tic:
    """Objeto que se puede esperar con await: cede el control para avanzar un paso de 10 ms."""
    def __await__(self):
        yield


class _Hecho:
    """Awaitable que termina enseguida (para funciones que admiten await opcional)."""
    def __await__(self):
        return
        yield


class Espacio:
    """Objeto con atributos, para simular módulos (port, color, motor_pair…)."""
    def __init__(self, nombre, **attrs):
        self.__dict__.update(attrs)
        self._nombre = nombre

    def __repr__(self):
        return f"<módulo {self._nombre}>"


def construir_api(m):
    """Crea los módulos simulados conectados al mundo m."""

    def tic():
        return _Tic()

    def revisar_puerto(p, tipo, funcion):
        if p not in TIPO_PUERTO:
            raise ErrorSpike(f"{funcion}: puerto no válido; usa port.A … port.F")
        if TIPO_PUERTO[p] != tipo:
            raise ErrorSpike(f"{funcion}: en el puerto {p} está el {PUERTOS[p]}, no un sensor/motor de tipo «{tipo}»")

    def velocidad(v):
        return max(-VEL_MAX, min(VEL_MAX, float(v)))

    # ---------------- motor_pair ----------------
    def par_listo(par, funcion):
        if m.par is None:
            raise ErrorSpike(f"{funcion}: primero configura el par con motor_pair.pair(motor_pair.PAIR_1, port.C, port.D)")

    def pair(par, izq, der):
        if (izq, der) != ("C", "D"):
            raise ErrorSpike(f"motor_pair.pair: en este robot el motor izquierdo está en C y el derecho en D "
                             f"(recibí port.{izq} y port.{der})")
        m.par = (izq, der)

    def unpair(par):
        m.par = None
        m.vel_izq = m.vel_der = 0.0

    def ruedas(direccion, vel):
        vel = velocidad(vel)
        direccion = max(-100, min(100, int(direccion)))
        if direccion >= 0:
            return vel, vel * (1 - direccion / 50)
        return vel * (1 + direccion / 50), vel

    def move(par, direccion, velocity=360, acceleration=None):
        par_listo(par, "motor_pair.move")
        m.vel_izq, m.vel_der = ruedas(direccion, velocity)

    def move_tank(par, vel_izq, vel_der, acceleration=None):
        par_listo(par, "motor_pair.move_tank")
        m.vel_izq, m.vel_der = velocidad(vel_izq), velocidad(vel_der)

    def stop(par, stop=None):
        m.vel_izq = m.vel_der = 0.0

    async def _mover_grados(grados, vi, vd):
        if grados < 0:
            vi, vd = -vi, -vd
        objetivo = abs(grados)
        m.vel_izq, m.vel_der = vi, vd
        rapida = max(abs(vi), abs(vd)) or 1
        recorrido = 0.0
        while recorrido < objetivo - 1e-9:
            falta = objetivo - recorrido
            if rapida * DT > falta:            # último paso: ajusta para no pasarse
                f = falta / (rapida * DT)
                m.vel_izq, m.vel_der = vi * f, vd * f
            movio = m.paso()
            if movio:
                recorrido += abs(m.vel_izq if abs(vi) >= abs(vd) else m.vel_der) * DT
            elif m.atascado >= 1.0:
                m.bloqueos += 1
                m.evento("aviso", "Motores bloqueados: el robot no puede avanzar (contacto)")
                break
            await tic()
        m.vel_izq = m.vel_der = 0.0

    async def move_for_degrees(par, grados, direccion, velocity=360, stop=None, acceleration=None, deceleration=None):
        par_listo(par, "motor_pair.move_for_degrees")
        await _mover_grados(float(grados), *ruedas(direccion, velocity))

    async def move_tank_for_degrees(par, grados, vel_izq, vel_der, stop=None, acceleration=None, deceleration=None):
        par_listo(par, "motor_pair.move_tank_for_degrees")
        await _mover_grados(float(grados), velocidad(vel_izq), velocidad(vel_der))

    async def _por_tiempo(ms, vi, vd):
        m.vel_izq, m.vel_der = vi, vd
        fin = m.t + ms / 1000
        while m.t < fin - 1e-9:
            m.paso()
            await tic()
        m.vel_izq = m.vel_der = 0.0

    async def move_for_time(par, ms, direccion, velocity=360, stop=None, acceleration=None, deceleration=None):
        par_listo(par, "motor_pair.move_for_time")
        await _por_tiempo(float(ms), *ruedas(direccion, velocity))

    async def move_tank_for_time(par, ms, vel_izq, vel_der, stop=None, acceleration=None, deceleration=None):
        par_listo(par, "motor_pair.move_tank_for_time")
        await _por_tiempo(float(ms), velocidad(vel_izq), velocidad(vel_der))

    motor_pair = Espacio("motor_pair", PAIR_1=0, PAIR_2=1, PAIR_3=2, pair=pair, unpair=unpair, move=move,
                         move_tank=move_tank, stop=stop, move_for_degrees=move_for_degrees,
                         move_tank_for_degrees=move_tank_for_degrees, move_for_time=move_for_time,
                         move_tank_for_time=move_tank_for_time)

    # ---------------- motor (pinza en A; lectura de encoders C y D) ----------------
    def solo_pinza(p, funcion):
        if p in ("C", "D"):
            raise ErrorSpike(f"{funcion}: C y D forman el par de motores; muévelos con motor_pair")
        revisar_puerto(p, "motor", funcion)

    def run(p, vel, acceleration=None):
        solo_pinza(p, "motor.run")
        m.vel_pinza = velocidad(vel)

    def motor_stop(p, stop=None):
        solo_pinza(p, "motor.stop")
        m.vel_pinza = 0.0

    async def run_for_degrees(p, grados, vel, stop=None, acceleration=None, deceleration=None):
        solo_pinza(p, "motor.run_for_degrees")
        objetivo = max(0.0, min(PINZA_MAX, m.pinza + float(grados)))
        await _pinza_hasta(objetivo, abs(velocidad(vel)))

    async def run_to_absolute_position(p, posicion, vel, direction=None, stop=None, acceleration=None, deceleration=None):
        solo_pinza(p, "motor.run_to_absolute_position")
        await _pinza_hasta(max(0.0, min(PINZA_MAX, float(posicion))), abs(velocidad(vel)))

    async def _pinza_hasta(objetivo, vel):
        vel = vel or 1
        while abs(m.pinza - objetivo) > 1e-6:
            falta = objetivo - m.pinza
            paso = vel * DT
            m.vel_pinza = (falta / DT) if abs(falta) <= paso else math.copysign(vel, falta)
            m.paso()
            await tic()
        m.vel_pinza = 0.0

    async def run_for_time(p, ms, vel, stop=None, acceleration=None, deceleration=None):
        solo_pinza(p, "motor.run_for_time")
        m.vel_pinza = velocidad(vel)
        fin = m.t + float(ms) / 1000
        while m.t < fin - 1e-9:
            m.paso()
            await tic()
        m.vel_pinza = 0.0

    def relative_position(p):
        revisar_puerto(p, "motor", "motor.relative_position")
        return int(round(m.enc[p] if p in m.enc else 0))

    def absolute_position(p):
        revisar_puerto(p, "motor", "motor.absolute_position")
        return int(round(m.pinza)) if p == "A" else int(round(m.enc[p])) % 360

    def reset_relative_position(p, valor):
        revisar_puerto(p, "motor", "motor.reset_relative_position")
        m.enc[p] = float(valor)

    def velocity(p):
        revisar_puerto(p, "motor", "motor.velocity")
        return int({"A": m.vel_pinza, "C": m.vel_izq, "D": m.vel_der}.get(p, 0))

    motor = Espacio("motor", run=run, stop=motor_stop, run_for_degrees=run_for_degrees,
                    run_to_absolute_position=run_to_absolute_position, run_for_time=run_for_time,
                    relative_position=relative_position, absolute_position=absolute_position,
                    reset_relative_position=reset_relative_position, velocity=velocity)

    # ---------------- sensores ----------------
    def color_color(p):
        revisar_puerto(p, "color", "color_sensor.color")
        nombre = m.color()
        m.lectura("color", p, nombre)
        return COLORES[nombre]

    def color_reflection(p):
        revisar_puerto(p, "color", "color_sensor.reflection")
        valor = REFLEXION[m.color()]
        m.lectura("reflexión", p, valor)
        return valor

    def dist(p):
        revisar_puerto(p, "distancia", "distance_sensor.distance")
        valor = m.distancia()
        m.lectura("distancia", p, valor)
        return valor

    def pressed(p):
        revisar_puerto(p, "fuerza", "force_sensor.pressed")
        valor = m.presionado()
        m.lectura("fuerza (presionado)", p, valor)
        return valor

    def force(p):
        revisar_puerto(p, "fuerza", "force_sensor.force")
        valor = (60 if (m.vel_izq or m.vel_der) else 25) if m.presionado() else 0
        m.lectura("fuerza (dN)", p, valor)
        return valor

    color_sensor = Espacio("color_sensor", color=color_color, reflection=color_reflection)
    distance_sensor = Espacio("distance_sensor", distance=dist)
    force_sensor = Espacio("force_sensor", pressed=pressed, force=force, raw=force)

    # ---------------- hub ----------------
    def write(texto, intensity=100, time_per_character=500):
        m.matriz = str(texto)
        m.evento("matriz", f"Matriz de luces: {texto}")
        return _Hecho()

    def clear():
        m.matriz = ""
        return _Hecho()

    async def beep(frecuencia=440, duracion=500, volume=100):
        m.evento("sonido", f"Sonido: {frecuencia} Hz, {duracion} ms")
        fin = m.t + duracion / 1000
        while m.t < fin - 1e-9:
            m.paso()
            await tic()

    def tilt_angles():
        return (m.yaw(), 0, 0)

    def reset_yaw(angulo=0):
        m.yaw_offset = 0.0
        m.yaw_offset = m.yaw() / 10 - angulo / 10

    port = Espacio("port", A="A", B="B", C="C", D="D", E="E", F="F")
    light_matrix = Espacio("light_matrix", write=write, clear=clear)
    sound = Espacio("sound", beep=beep)
    motion_sensor = Espacio("motion_sensor", tilt_angles=tilt_angles, reset_yaw=reset_yaw)
    hub = Espacio("hub", port=port, light_matrix=light_matrix, sound=sound, motion_sensor=motion_sensor)

    # ---------------- runloop ----------------
    async def sleep_ms(ms):
        fin = m.t + float(ms) / 1000
        while m.t < fin - 1e-9:
            m.paso()
            await tic()

    def run_loop(*corrutinas):
        for c in corrutinas:
            if not hasattr(c, "send"):
                raise ErrorSpike("runloop.run espera una corrutina, por ejemplo runloop.run(main())")
            m.corrida = True
            try:
                while True:
                    c.send(None)
            except StopIteration:
                pass
        m.vel_izq = m.vel_der = m.vel_pinza = 0.0

    runloop = Espacio("runloop", run=run_loop, sleep_ms=sleep_ms)
    color = Espacio("color", **COLORES)
    return {"hub": hub, "motor_pair": motor_pair, "motor": motor, "color_sensor": color_sensor,
            "distance_sensor": distance_sensor, "force_sensor": force_sensor, "runloop": runloop,
            "color": color, "math": math}


# ============================================================================
# Subconjunto admitido (para validar con ast y para la documentación)
# ============================================================================
API = {
    # nombre: (asíncrona, mínimo de argumentos posicionales, máximo, palabras clave admitidas)
    "motor_pair.pair": (False, 3, 3, ()),
    "motor_pair.unpair": (False, 1, 1, ()),
    "motor_pair.move": (False, 2, 2, ("velocity", "acceleration")),
    "motor_pair.move_tank": (False, 3, 3, ("acceleration",)),
    "motor_pair.stop": (False, 1, 1, ("stop",)),
    "motor_pair.move_for_degrees": (True, 3, 3, ("velocity", "stop", "acceleration", "deceleration")),
    "motor_pair.move_tank_for_degrees": (True, 4, 4, ("stop", "acceleration", "deceleration")),
    "motor_pair.move_for_time": (True, 3, 3, ("velocity", "stop", "acceleration", "deceleration")),
    "motor_pair.move_tank_for_time": (True, 4, 4, ("stop", "acceleration", "deceleration")),
    "motor.run": (False, 2, 2, ("acceleration",)),
    "motor.stop": (False, 1, 1, ("stop",)),
    "motor.run_for_degrees": (True, 3, 3, ("stop", "acceleration", "deceleration")),
    "motor.run_to_absolute_position": (True, 3, 3, ("direction", "stop", "acceleration", "deceleration")),
    "motor.run_for_time": (True, 3, 3, ("stop", "acceleration", "deceleration")),
    "motor.relative_position": (False, 1, 1, ()),
    "motor.absolute_position": (False, 1, 1, ()),
    "motor.reset_relative_position": (False, 2, 2, ()),
    "motor.velocity": (False, 1, 1, ()),
    "color_sensor.color": (False, 1, 1, ()),
    "color_sensor.reflection": (False, 1, 1, ()),
    "distance_sensor.distance": (False, 1, 1, ()),
    "force_sensor.pressed": (False, 1, 1, ()),
    "force_sensor.force": (False, 1, 1, ()),
    "force_sensor.raw": (False, 1, 1, ()),
    "light_matrix.write": (None, 1, 1, ("intensity", "time_per_character")),   # None: await opcional
    "light_matrix.clear": (None, 0, 0, ()),
    "sound.beep": (True, 0, 3, ("volume",)),
    "motion_sensor.tilt_angles": (False, 0, 0, ()),
    "motion_sensor.reset_yaw": (False, 1, 1, ()),
    "runloop.run": (False, 1, 9, ()),
    "runloop.sleep_ms": (True, 1, 1, ()),
}
CONSTANTES = {
    "port": set("ABCDEF"),
    "motor_pair": {"PAIR_1", "PAIR_2", "PAIR_3"},
    "color": set(COLORES),
    "math": {"pi", "e"},
}
FUNCIONES_MATH = {"sqrt", "sin", "cos", "tan", "atan2", "radians", "degrees", "floor", "ceil", "fabs", "hypot"}
IMPORTABLES = {"motor_pair", "motor", "runloop", "color_sensor", "distance_sensor", "force_sensor", "color", "math"}
DESDE_HUB = {"port", "light_matrix", "sound", "motion_sensor"}
BUILTINS = {"print", "range", "len", "abs", "min", "max", "round", "int", "float", "str", "bool",
            "list", "tuple", "enumerate", "sum"}
NODOS_PROHIBIDOS = {
    "ClassDef": "las clases", "Lambda": "lambda", "With": "with", "AsyncWith": "async with",
    "AsyncFor": "async for", "Try": "try/except", "Raise": "raise", "Delete": "del",
    "Yield": "yield", "YieldFrom": "yield from", "GeneratorExp": "generadores",
    "ListComp": "listas por comprensión", "SetComp": "conjuntos por comprensión",
    "DictComp": "diccionarios por comprensión", "NamedExpr": "el operador :=",
    "Match": "match/case", "Starred": "el operador *", "Global": None, "Nonlocal": None,
}
if hasattr(ast, "TryStar"):
    NODOS_PROHIBIDOS["TryStar"] = "try/except*"


def validar_programa(codigo):
    """Revisa el programa completo con ast antes de ejecutarlo (como en el Challenge #4).

    Lanza ErrorDeCodigo(línea, motivo) si algo no pertenece al subconjunto admitido.
    Devuelve el árbol ya revisado.
    """
    try:
        arbol = ast.parse(codigo)
    except SyntaxError as e:
        raise ErrorDeCodigo(e.lineno or 1, f"error de sintaxis ({e.msg})")

    modulos = {}          # alias -> módulo
    propias = {}          # nombre de función -> es async
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            propias[nodo.name] = isinstance(nodo, ast.AsyncFunctionDef)
    padres = {}
    for nodo in ast.walk(arbol):
        for hijo in ast.iter_child_nodes(nodo):
            padres[hijo] = nodo

    hay_run = False
    for nodo in ast.walk(arbol):
        linea = getattr(nodo, "lineno", 1)
        nombre_nodo = type(nodo).__name__
        if nombre_nodo in NODOS_PROHIBIDOS and NODOS_PROHIBIDOS[nombre_nodo]:
            raise ErrorDeCodigo(linea, f"no se admite {NODOS_PROHIBIDOS[nombre_nodo]} en este simulador")

        if isinstance(nodo, ast.Import):
            for a in nodo.names:
                if a.name == "hub":
                    raise ErrorDeCodigo(linea, "usa «from hub import port, light_matrix, sound, motion_sensor»")
                if a.name not in IMPORTABLES:
                    raise ErrorDeCodigo(linea, f"módulo no compatible: «{a.name}» (admitidos: "
                                               f"{', '.join(sorted(IMPORTABLES))})")
                modulos[a.asname or a.name] = a.name
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.module == "spike":
                raise ErrorDeCodigo(linea, "«from spike import …» es la API antigua de SPIKE; usa la de SPIKE 3 "
                                           "(from hub import port, import motor_pair, runloop…)")
            if nodo.module != "hub":
                raise ErrorDeCodigo(linea, f"importación no compatible: from {nodo.module} import …")
            for a in nodo.names:
                if a.name not in DESDE_HUB:
                    raise ErrorDeCodigo(linea, f"«{a.name}» no está disponible en hub (admitidos: "
                                               f"{', '.join(sorted(DESDE_HUB))})")
                modulos[a.asname or a.name] = a.name

        elif isinstance(nodo, ast.Name) and nodo.id.startswith("__"):
            raise ErrorDeCodigo(linea, f"el nombre «{nodo.id}» no está permitido")
        elif isinstance(nodo, ast.Attribute):
            if nodo.attr.startswith("_"):
                raise ErrorDeCodigo(linea, f"el atributo «{nodo.attr}» no está permitido")

        elif isinstance(nodo, ast.Call):
            f = nodo.func
            if isinstance(f, ast.Name):
                if f.id in propias:
                    if propias[f.id] and not isinstance(padres.get(nodo), ast.Await) and not _es_arg_de_run(nodo, padres):
                        raise ErrorDeCodigo(linea, f"{f.id}() es async: llámala con await")
                elif f.id not in BUILTINS:
                    raise ErrorDeCodigo(linea, f"llamada no compatible: {f.id}()")
                continue
            if not (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)):
                raise ErrorDeCodigo(linea, "llamada no compatible (usa modulo.funcion(...))")
            base = modulos.get(f.value.id)
            if base is None:
                raise ErrorDeCodigo(linea, f"«{f.value.id}» no está importado o no es un módulo de SPIKE")
            completo = f"{base}.{f.attr}"
            if base == "math":
                if f.attr not in FUNCIONES_MATH:
                    raise ErrorDeCodigo(linea, f"llamada no compatible: math.{f.attr}()")
                continue
            if completo not in API:
                raise ErrorDeCodigo(linea, f"llamada no compatible con este simulador: {completo}()")
            asincrona, minimo, maximo, claves = API[completo]
            if not (minimo <= len(nodo.args) <= maximo):
                esperado = f"{minimo}" if minimo == maximo else f"entre {minimo} y {maximo}"
                raise ErrorDeCodigo(linea, f"{completo}() recibe {esperado} argumentos posicionales "
                                           f"(recibió {len(nodo.args)})")
            for k in nodo.keywords:
                if k.arg not in claves:
                    raise ErrorDeCodigo(linea, f"{completo}() no admite el argumento «{k.arg}»")
            esperado_await = isinstance(padres.get(nodo), ast.Await)
            if asincrona is True and not esperado_await:
                raise ErrorDeCodigo(linea, f"{completo}() tarda en terminar: escríbela con await")
            if asincrona is False and esperado_await:
                raise ErrorDeCodigo(linea, f"{completo}() termina enseguida: no lleva await")
            if completo == "runloop.run":
                hay_run = True

        elif isinstance(nodo, ast.Await):
            v = nodo.value
            if not isinstance(v, ast.Call):
                raise ErrorDeCodigo(linea, "await debe ir delante de una llamada")
            if isinstance(v.func, ast.Name) and v.func.id in propias and not propias[v.func.id]:
                raise ErrorDeCodigo(linea, f"{v.func.id}() no es async: quita el await")
            dentro_async = False
            p = padres.get(nodo)
            while p is not None:
                if isinstance(p, ast.AsyncFunctionDef):
                    dentro_async = True
                    break
                if isinstance(p, ast.FunctionDef):
                    break
                p = padres.get(p)
            if not dentro_async:
                raise ErrorDeCodigo(linea, "await solo se puede usar dentro de una función async def")

    for nodo in ast.walk(arbol):        # atributos que no son llamadas: port.C, color.RED…
        if isinstance(nodo, ast.Attribute) and isinstance(nodo.value, ast.Name) and not isinstance(padres.get(nodo), ast.Call):
            base = modulos.get(nodo.value.id)
            if base in CONSTANTES and nodo.attr not in CONSTANTES[base]:
                raise ErrorDeCodigo(nodo.lineno, f"{base}.{nodo.attr} no existe")
        if isinstance(nodo, ast.Attribute) and isinstance(padres.get(nodo), ast.Call) and padres[nodo].func is not nodo:
            base = modulos.get(nodo.value.id) if isinstance(nodo.value, ast.Name) else None
            if base in CONSTANTES and nodo.attr not in CONSTANTES[base]:
                raise ErrorDeCodigo(nodo.lineno, f"{base}.{nodo.attr} no existe")
    if not hay_run:
        raise ErrorDeCodigo(len(codigo.splitlines()) or 1,
                            "falta iniciar el programa con runloop.run(main()) al final")
    return arbol


def _es_arg_de_run(nodo, padres):
    p = padres.get(nodo)
    return (isinstance(p, ast.Call) and isinstance(p.func, ast.Attribute) and p.func.attr == "run")


# ============================================================================
# Ejecución
# ============================================================================
BUILTINS_SEGUROS = {n: __builtins__[n] if isinstance(__builtins__, dict) else getattr(__builtins__, n)
                    for n in BUILTINS}
BUILTINS_SEGUROS.update({"True": True, "False": False, "None": None})


def ejecutar(codigo, escenario=None):
    """Valida y ejecuta un programa. Devuelve un diccionario con todo el resultado."""
    escenario = escenario or escenario_por_defecto()
    m = Mundo(escenario)
    m.corrida = False
    m.cuadro()
    resultado = {"ok": True, "error": None}
    try:
        validar_programa(codigo)
    except ErrorDeCodigo as e:
        resultado.update(ok=False, error={"tipo": "codigo", "linea": e.linea,
                                          "mensaje": f"Código rechazado en la línea {e.linea}: {e.motivo}. "
                                                     "No se ejecutó nada."})
        return _empaquetar(m, resultado)

    api = construir_api(m)
    impresos = []

    def imprimir(*args, sep=" ", end="\n"):
        texto = sep.join(str(a) for a in args)
        impresos.append(texto)
        m.evento("print", texto)

    def importar(nombre, globals=None, locals=None, fromlist=(), level=0):
        if nombre in api:
            return api[nombre]
        raise ImportError(nombre)

    seguros = dict(BUILTINS_SEGUROS)
    seguros["print"] = imprimir
    seguros["__import__"] = importar
    entorno = {"__builtins__": seguros, "__name__": "__main__"}

    def rastreador(frame, evento, arg):
        if frame.f_code.co_filename != "<programa>":
            return None
        if evento == "return":
            # al volver de una función del programa, la línea actual es la de quien la llamó
            atras = frame.f_back
            if atras is not None and atras.f_code.co_filename == "<programa>":
                m.linea = atras.f_lineno
            return rastreador
        if evento == "line":
            m.linea = frame.f_lineno
            m.lineas_ejecutadas += 1
            m.lineas_sin_avance += 1
            if m.lineas_sin_avance > LIMITE_SIN_AVANCE:
                raise LimiteEjecucion(f"se ejecutaron {LIMITE_SIN_AVANCE} líneas seguidas sin que avance el tiempo: "
                                      "posible ciclo infinito (dentro del ciclo usa await, por ejemplo "
                                      "await runloop.sleep_ms(10))")
            if m.lineas_ejecutadas > LIMITE_LINEAS:
                raise LimiteEjecucion(f"se superó el límite de {LIMITE_LINEAS} líneas ejecutadas")
        return rastreador

    anterior = sys.gettrace()
    sys.settrace(rastreador)
    try:
        exec(compile(codigo, "<programa>", "exec"), entorno)
    except (ErrorSpike, LimiteEjecucion) as e:
        tipo = "limite" if isinstance(e, LimiteEjecucion) else "api"
        linea = _linea_del_error(e) or m.linea
        resultado.update(ok=False, error={"tipo": tipo, "linea": linea,
                                          "mensaje": f"Ejecución detenida en la línea {linea}: {e}."})
    except Exception as e:                                 # error de Python del programa del usuario
        linea = _linea_del_error(e) or m.linea
        resultado.update(ok=False, error={"tipo": "python", "linea": linea,
                                          "mensaje": f"Error de Python en la línea {linea}: "
                                                     f"{type(e).__name__}: {e}"})
    finally:
        sys.settrace(anterior)
    m.vel_izq = m.vel_der = m.vel_pinza = 0.0
    m.cuadro()
    resultado["impresos"] = impresos
    return _empaquetar(m, resultado)


def _linea_del_error(e):
    tb = e.__traceback__
    linea = None
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == "<programa>":
            linea = tb.tb_lineno
        tb = tb.tb_next
    return linea


def _empaquetar(m, resultado):
    logradas = sum(1 for v in m.operaciones.values() if v is not None)
    resultado.update({
        "resumen": {
            "tiempo_s": round(m.t, 2),
            "operaciones": m.operaciones,
            "logradas": logradas,
            "contactos": m.contactos,
            "toques_componentes": m.toques,
            "bloqueos": m.bloqueos,
            "lineas_ejecutadas": m.lineas_ejecutadas,
            "estado": ("completada" if logradas == 2 and resultado["ok"] else
                       "error" if not resultado["ok"] else "incompleta"),
        },
        "eventos": m.eventos,
        "lecturas": m.lecturas,
        "cuadros": m.cuadros,
    })
    return resultado


def ejecutar_json(codigo, escenario_json=None):
    """Puente para la página web: recibe y devuelve texto JSON."""
    escenario = json.loads(escenario_json) if escenario_json else None
    return json.dumps(ejecutar(codigo, escenario), ensure_ascii=False)


def sensores_json(escenario_json):
    """Lecturas de los tres sensores con el robot en su posición de salida, sin ejecutar nada.
    La página la usa para mostrar cómo cambian las lecturas al editar el escenario."""
    m = Mundo(json.loads(escenario_json))
    return json.dumps({"color": m.color(), "presionado": m.presionado(), "distancia": m.distancia(),
                       "choca": m.choca(m.x, m.y, m.rumbo)}, ensure_ascii=False)


def informe_texto(r):
    s = r["resumen"]
    ops = s["operaciones"]
    lineas = [f"Tiempo simulado: {s['tiempo_s']} s",
              f"Operación 1 (sección integrada): {'sí, a los ' + str(ops['seccion']) + ' s' if ops['seccion'] is not None else 'no'}",
              f"Operación 2 (punta colocada): {'sí, a los ' + str(ops['punta']) + ' s' if ops['punta'] is not None else 'no'}",
              f"Operaciones logradas: {s['logradas']} de 2",
              f"Contactos con obstáculos o bordes: {s['contactos']}",
              f"Bloqueos de motores (errores de alineación): {s['bloqueos']}",
              f"Estado: {s['estado']}"]
    if r["error"]:
        lineas.append(r["error"]["mensaje"])
    return "\n".join(lineas)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    with open(sys.argv[1], encoding="utf-8") as f:
        codigo = f.read()
    escenario = None
    if len(sys.argv) > 2:
        with open(sys.argv[2], encoding="utf-8") as f:
            escenario = json.load(f)
    r = ejecutar(codigo, escenario)
    for ev in r["eventos"]:
        print(f"[{ev['t']:7.2f} s] L{ev['linea']:<3} {ev['texto']}")
    print()
    print(informe_texto(r))
