# Prueba de un error durante la ejecución: se pide el color al puerto F,
# donde está el sensor de distancia. El simulador debe detenerse e indicar la línea.
from hub import port
import motor_pair, runloop, color_sensor


async def main():
    motor_pair.pair(motor_pair.PAIR_1, port.C, port.D)
    await motor_pair.move_for_degrees(motor_pair.PAIR_1, 200, 0)
    print(color_sensor.color(port.F))


runloop.run(main())
