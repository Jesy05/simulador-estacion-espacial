# Prueba del sensor de distancia (puerto F): mide al inicio, avanza y frena a 100 mm
# de lo que tenga enfrente, sin tocarlo. Ejecútala con el obstáculo en distintos lugares.
from hub import port, light_matrix
import motor_pair, motor, runloop, distance_sensor


async def main():
    motor_pair.pair(motor_pair.PAIR_1, port.C, port.D)
    print("Lectura inicial:", distance_sensor.distance(port.F), "mm")
    motor_pair.move(motor_pair.PAIR_1, 0, velocity=400)
    while True:
        d = distance_sensor.distance(port.F)
        if d != -1 and d < 100:
            break
        await runloop.sleep_ms(10)
    motor_pair.stop(motor_pair.PAIR_1)
    recorrido = motor.relative_position(port.C) / 360 * 175.9
    print("Frené a", distance_sensor.distance(port.F), "mm después de recorrer", round(recorrido), "mm")
    light_matrix.write("STOP")


runloop.run(main())
