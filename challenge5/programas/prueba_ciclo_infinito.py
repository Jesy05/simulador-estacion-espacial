# Prueba del límite de ejecución: un ciclo que nunca termina y no usa await.
# El simulador debe detenerlo e indicar la línea.
from hub import port
import motor_pair, runloop, distance_sensor


async def main():
    motor_pair.pair(motor_pair.PAIR_1, port.C, port.D)
    motor_pair.move(motor_pair.PAIR_1, 0, velocity=300)
    vueltas = 0
    while distance_sensor.distance(port.F) > 50:
        vueltas = vueltas + 1          # falta await runloop.sleep_ms(...): el robot nunca avanza
    motor_pair.stop(motor_pair.PAIR_1)


runloop.run(main())
