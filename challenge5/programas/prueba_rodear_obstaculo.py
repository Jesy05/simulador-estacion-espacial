# Prueba: frenar antes de un obstáculo y rodearlo.
# El robot avanza hacia el este. Si el sensor de distancia (F) ve algo a menos de 150 mm,
# frena, lo rodea por arriba (norte) y vuelve a su carril. Termina al llegar a la plataforma
# amarilla (sensor de color E). Funciona con la sección del cohete o con un obstáculo que agregues
# delante del robot, por ejemplo en (450, 400).
from hub import port, light_matrix, sound
import motor_pair, runloop, distance_sensor, color_sensor, color

PAR = motor_pair.PAIR_1
VELOCIDAD = 400
DISTANCIA_SEGURA = 150      # mm
GIRO_90 = 180               # grados de rueda


def grados(mm):
    return int(mm / 175.9 * 360)


async def girar(direccion):
    # direccion = 100 -> derecha, -100 -> izquierda
    await motor_pair.move_for_degrees(PAR, GIRO_90, direccion, velocity=300)


async def rodear():
    light_matrix.write("!")
    await sound.beep(440, 150)
    await girar(-100)                                              # izquierda (norte)
    await motor_pair.move_for_degrees(PAR, grados(250), 0, velocity=VELOCIDAD)
    await girar(100)                                               # derecha (este)
    await motor_pair.move_for_degrees(PAR, grados(700), 0, velocity=VELOCIDAD)
    await girar(100)                                               # derecha (sur)
    await motor_pair.move_for_degrees(PAR, grados(250), 0, velocity=VELOCIDAD)
    await girar(-100)                                              # izquierda (este): de vuelta al carril
    light_matrix.write("")


async def main():
    motor_pair.pair(PAR, port.C, port.D)
    rodeos = 0
    while rodeos < 3:
        motor_pair.move(PAR, 0, velocity=VELOCIDAD)
        while True:
            if color_sensor.color(port.E) == color.YELLOW:
                motor_pair.stop(PAR)
                light_matrix.write("OK")
                print("Llegué a la plataforma después de rodear", rodeos, "obstáculo(s)")
                return
            d = distance_sensor.distance(port.F)
            if d != -1 and d < DISTANCIA_SEGURA:
                break
            await runloop.sleep_ms(10)
        motor_pair.stop(PAR)
        print("Obstáculo a", d, "mm: lo rodeo")
        await rodear()
        rodeos = rodeos + 1
    print("Demasiados obstáculos: me detengo")


runloop.run(main())
