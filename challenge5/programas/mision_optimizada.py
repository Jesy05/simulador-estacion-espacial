# Misión de ensamblaje del cohete — VERSIÓN AJUSTADA (optimizada)
# Operación 1: llevar la sección del cohete a la plataforma amarilla.
# Operación 2: colocar la punta del cohete sobre la sección.
#
# Puertos: C = motor izquierdo, D = motor derecho, A = pinza,
#          B = sensor de fuerza (tope), E = sensor de color, F = sensor de distancia.
# Decisiones con los tres sensores:
#   - distancia (F): frena antes de tocar la sección y vigila obstáculos en el camino;
#   - color (E): confirma que lo que tiene enfrente es la sección (marca azul) y suelta
#     las piezas al entrar en la plataforma (amarillo); en la marca roja baja la velocidad;
#   - fuerza (B): detecta el contacto con la punta para saber cuándo cerrar la pinza.

from hub import port, light_matrix, sound
import motor_pair, motor, runloop, color_sensor, distance_sensor, force_sensor, color

PAR = motor_pair.PAIR_1
RAPIDA = 500          # °/s
LENTA = 200           # °/s
GIRO_90 = 180         # grados de rueda para girar 90° en el lugar


def grados(mm):
    # 56 mm de diámetro de rueda -> 175.9 mm por vuelta
    return int(mm / 175.9 * 360)


async def cerrar_pinza():
    await motor.run_for_degrees(port.A, 90, 300)


async def abrir_pinza():
    await motor.run_for_degrees(port.A, -90, 300)


async def girar(lados):
    # lados = 1 -> 90° a la derecha, -1 -> 90° a la izquierda, 2 -> media vuelta
    direccion = 100 if lados > 0 else -100
    await motor_pair.move_for_degrees(PAR, GIRO_90 * abs(lados), direccion, velocity=300)


async def avanzar_hasta_color(objetivo, seguridad):
    # Avanza hasta ver el color objetivo. Si el sensor de distancia ve algo a menos de
    # «seguridad» mm (un obstáculo), frena antes del contacto y devuelve False.
    motor_pair.move(PAR, 0, velocity=RAPIDA)
    while color_sensor.color(port.E) != objetivo:
        d = distance_sensor.distance(port.F)
        if d != -1 and d < seguridad:
            motor_pair.stop(PAR)
            light_matrix.write("!")
            print("Obstáculo a", d, "mm: me detengo antes del contacto")
            return False
        await runloop.sleep_ms(10)
    motor_pair.stop(PAR)
    return True


async def main():
    motor_pair.pair(PAR, port.C, port.D)

    # ---------- Operación 1: sección ----------
    light_matrix.write("1")
    motor_pair.move(PAR, 0, velocity=RAPIDA)
    while True:
        d = distance_sensor.distance(port.F)
        if d != -1 and d < 150:
            motor_pair.move(PAR, 0, velocity=LENTA)       # se acerca despacio
        if d != -1 and d < 25:
            break
        await runloop.sleep_ms(10)
    motor_pair.stop(PAR)

    if color_sensor.color(port.E) != color.BLUE:
        light_matrix.write("?")
        print("Lo que tengo enfrente no está sobre la marca azul: no es la sección")
        return
    await cerrar_pinza()

    # con la sección delante (76 mm), frena a 100 mm de cualquier obstáculo
    if not await avanzar_hasta_color(color.YELLOW, 100):
        return
    await abrir_pinza()
    await sound.beep(660, 200)

    # ---------- Operación 2: punta ----------
    light_matrix.write("2")
    await motor_pair.move_for_degrees(PAR, grados(-100), 0, velocity=RAPIDA)
    await girar(1)
    await motor_pair.move_for_degrees(PAR, grados(150), 0, velocity=RAPIDA)
    await girar(-1)
    await motor_pair.move_for_degrees(PAR, grados(241), 0, velocity=RAPIDA)
    await girar(1)

    motor_pair.move(PAR, 0, velocity=RAPIDA)
    while not force_sensor.pressed(port.B):
        if color_sensor.color(port.E) == color.RED:
            motor_pair.move(PAR, 0, velocity=LENTA)       # marca roja: la punta está cerca
        await runloop.sleep_ms(10)
    motor_pair.stop(PAR)
    await cerrar_pinza()

    await girar(2)
    # con la punta delante (56 mm), frena a 60 mm; la sección ya colocada queda a ~105 mm
    if not await avanzar_hasta_color(color.YELLOW, 60):
        return
    await abrir_pinza()

    light_matrix.write("OK")
    await sound.beep(880, 300)


runloop.run(main())
