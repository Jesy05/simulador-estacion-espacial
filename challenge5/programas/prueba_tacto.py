# Prueba del sensor de fuerza (puerto B): avanza hasta que el tope frontal toca algo,
# muestra la lectura, retrocede y comprueba que deja de estar presionado.
from hub import port, light_matrix
import motor_pair, runloop, force_sensor


async def main():
    motor_pair.pair(motor_pair.PAIR_1, port.C, port.D)
    print("Al inicio, ¿presionado?", force_sensor.pressed(port.B))
    motor_pair.move(motor_pair.PAIR_1, 0, velocity=250)
    while not force_sensor.pressed(port.B):
        await runloop.sleep_ms(10)
    print("Contacto. Fuerza:", force_sensor.force(port.B), "dN")
    motor_pair.stop(motor_pair.PAIR_1)
    light_matrix.write("TOQUE")
    await motor_pair.move_for_degrees(motor_pair.PAIR_1, -100, 0, velocity=250)
    print("Después de retroceder, ¿presionado?", force_sensor.pressed(port.B))


runloop.run(main())
