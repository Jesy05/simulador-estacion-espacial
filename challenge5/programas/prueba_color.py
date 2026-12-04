# Prueba del sensor de color (puerto E): avanza despacio y avisa cada vez que cambia
# el color bajo el sensor; se detiene al reconocer la marca azul de la sección.
from hub import port, light_matrix
import motor_pair, runloop, color_sensor, color


async def main():
    motor_pair.pair(motor_pair.PAIR_1, port.C, port.D)
    motor_pair.move(motor_pair.PAIR_1, 0, velocity=200)
    anterior = -2
    while True:
        c = color_sensor.color(port.E)
        if c != anterior:
            print("Color bajo el sensor:", c)
            anterior = c
        if c == color.BLUE:
            light_matrix.write("AZUL")
            print("Marca azul reconocida: zona de la sección")
            break
        await runloop.sleep_ms(10)
    motor_pair.stop(motor_pair.PAIR_1)


runloop.run(main())
