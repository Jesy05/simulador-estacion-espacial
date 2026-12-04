# Prueba de una instrucción no compatible: motor_pair.fly no existe en SPIKE Prime.
# El simulador debe rechazar el programa e indicar la línea, sin mover el robot.
from hub import port
import motor_pair, runloop


async def main():
    motor_pair.pair(motor_pair.PAIR_1, port.C, port.D)
    await motor_pair.move_for_degrees(motor_pair.PAIR_1, 360, 0)
    motor_pair.fly(motor_pair.PAIR_1, 100)


runloop.run(main())
