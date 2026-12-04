# Misión de ensamblaje del cohete — VERSIÓN INICIAL (antes del ajuste)
# Recorre la ruta solo con distancias medidas a ojo sobre el mapa (grados de rueda fijos)
# y a velocidad baja. Usa los sensores solo para avisar, no para decidir dónde parar.

from hub import port, light_matrix, sound
import motor_pair, motor, runloop, color_sensor, distance_sensor, force_sensor, color

PAR = motor_pair.PAIR_1
VEL = 250
GIRO_90 = 180


def grados(mm):
    return int(mm / 175.9 * 360)


async def main():
    motor_pair.pair(PAR, port.C, port.D)

    # Operación 1: la sección está "a unos 45 cm" de la salida
    light_matrix.write("1")
    await motor_pair.move_for_degrees(PAR, grados(450), 0, velocity=VEL)
    print("Distancia al llegar a la sección:", distance_sensor.distance(port.F), "mm")
    await motor.run_for_degrees(port.A, 90, 300)
    # la plataforma está "a unos 40 cm" más
    await motor_pair.move_for_degrees(PAR, grados(400), 0, velocity=VEL)
    print("Color al soltar la sección:", color_sensor.color(port.E))
    await motor.run_for_degrees(port.A, -90, 300)

    # Operación 2: la punta está al sur de la plataforma
    light_matrix.write("2")
    await motor_pair.move_for_degrees(PAR, grados(-100), 0, velocity=VEL)
    await motor_pair.move_for_degrees(PAR, GIRO_90, 100, velocity=VEL)
    await motor_pair.move_for_degrees(PAR, grados(150), 0, velocity=VEL)
    await motor_pair.move_for_degrees(PAR, GIRO_90, -100, velocity=VEL)
    await motor_pair.move_for_degrees(PAR, grados(200), 0, velocity=VEL)
    await motor_pair.move_for_degrees(PAR, GIRO_90, 100, velocity=VEL)
    await motor_pair.move_for_degrees(PAR, grados(200), 0, velocity=VEL)
    print("¿Tocando la punta?", force_sensor.pressed(port.B))
    await motor.run_for_degrees(port.A, 90, 300)
    await motor_pair.move_for_degrees(PAR, GIRO_90 * 2, 100, velocity=VEL)
    await motor_pair.move_for_degrees(PAR, grados(200), 0, velocity=VEL)
    await motor.run_for_degrees(port.A, -90, 300)

    light_matrix.write("FIN")
    await sound.beep(880, 300)


runloop.run(main())
