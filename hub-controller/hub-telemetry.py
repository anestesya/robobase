"""
Hub Telemetry Only - Pybricks (LEGO MINDSTORMS Robot Inventor Hub)
===================================================================
Roda diretamente no hub e envia telemetria continuamente sem exigir
controle Xbox conectado.
"""

from pybricks.hubs import InventorHub
from pybricks.pupdevices import Motor, UltrasonicSensor, ColorSensor
from pybricks.parameters import Port, Direction, Color
from pybricks.tools import wait

# Loop principal (50 Hz) e telemetria periodica (10 Hz)
LOOP_MS = 20
SEND_EVERY_LOOPS = 5

hub = InventorHub()

try:
    motor_a = Motor(Port.A)
except Exception:
    motor_a = None

try:
    motor_b = Motor(Port.B, Direction.CLOCKWISE)
except Exception:
    motor_b = None

try:
    motor_e = Motor(Port.E, Direction.CLOCKWISE)
except Exception:
    motor_e = None

if motor_b is not None:
    motor_b.reset_angle(0)
if motor_e is not None:
    motor_e.reset_angle(0)

try:
    sensor_dist = UltrasonicSensor(Port.C)
except Exception:
    sensor_dist = None

try:
    sensor_cor = ColorSensor(Port.D)
except Exception:
    sensor_cor = None


def enviar_telemetria():
    print("=== TELEMETRIA ===")

    try:
        print("TEMP:{}".format(hub.imu.temperature()))
    except Exception as err:
        print("TEMP:ERRO {}".format(err))

    try:
        mot_a = motor_a.angle() if motor_a is not None else "NA"
        mot_b = motor_b.angle() if motor_b is not None else "NA"
        mot_e = motor_e.angle() if motor_e is not None else "NA"
        print("MOT-A:{} MOT-B:{} MOT-E:{}".format(mot_a, mot_b, mot_e))
    except Exception as err:
        print("MOT:ERRO {}".format(err))

    if sensor_dist is not None:
        try:
            print("DIST:{} mm".format(sensor_dist.distance()))
        except Exception as err:
            print("DIST:ERRO {}".format(err))

    if sensor_cor is not None:
        try:
            nome_cor = {
                Color.RED: "RED",
                Color.GREEN: "GREEN",
                Color.BLUE: "BLUE",
                Color.YELLOW: "YELLOW",
                Color.WHITE: "WHITE",
                Color.BLACK: "BLACK",
                Color.ORANGE: "ORANGE",
                Color.MAGENTA: "MAGENTA",
                Color.VIOLET: "VIOLET",
                Color.NONE: "NONE",
            }
            cor_obj = sensor_cor.color()
            cor_nome = nome_cor.get(cor_obj, "NONE")
            reflexao = sensor_cor.reflection()
            ambiente = sensor_cor.ambient()
            h, s, v = sensor_cor.hsv()
            print(
                "COR:{} R:{} A:{} H:{} S:{} V:{}".format(
                    cor_nome, reflexao, ambiente, h, s, v
                )
            )
        except Exception as err:
            print("COR:ERRO {}".format(err))

    try:
        heading = hub.imu.heading()
        pitch, roll = hub.imu.tilt()
        print("IMU-ORI H:{} P:{} R:{}".format(heading, pitch, roll))
    except Exception as err:
        print("IMU-ORI:ERRO {}".format(err))

    try:
        gx, gy, gz = hub.imu.angular_velocity()
        print("IMU-GYRO X:{} Y:{} Z:{}".format(gx, gy, gz))
    except Exception as err:
        print("IMU-GYRO:ERRO {}".format(err))

    try:
        ax, ay, az = hub.imu.acceleration()
        print("IMU-ACEL X:{} Y:{} Z:{}".format(ax, ay, az))
    except Exception as err:
        print("IMU-ACEL:ERRO {}".format(err))

    print("==================")


# Estado seguro: sem comandos de movimento
if motor_a is not None:
    motor_a.brake()
if motor_b is not None:
    motor_b.brake()
if motor_e is not None:
    motor_e.brake()

hub.display.text("DATA")
hub.light.on(Color.GREEN)
hub.speaker.beep(frequency=880, duration=180)

loops_since_telemetry = 0

while True:
    loops_since_telemetry += 1
    if loops_since_telemetry >= SEND_EVERY_LOOPS:
        enviar_telemetria()
        loops_since_telemetry = 0
        hub.light.on(Color.YELLOW)
        wait(30)
        hub.light.on(Color.GREEN)

    wait(LOOP_MS)
