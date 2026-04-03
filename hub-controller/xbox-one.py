"""
Xbox One Controller — Pybricks (LEGO MINDSTORMS Robot Inventor Hub)
====================================================================
Roda DIRETAMENTE no Hub via firmware Pybricks >= 3.3.
O controle Xbox se pareia nativamente com o hub — sem PC/Mac intermediário.

Controladores compatíveis:
  - Xbox One  (Revisão 2 em diante — modelos com Bluetooth LE)
  - Xbox Series S/X
  - Xbox Elite 2
  NÃO compatível: Xbox One Rev.1 original e Xbox Elite 1ª geração.

Como parear:
  1. Ligue o hub — display mostrará "PAIR" e LED azul piscará.
  2. Segure o botão de pareamento (topo do controle, ~3 s) até o LED piscar rápido.
  3. Aguarde — o hub conecta automaticamente.
  4. LED verde + bip = controle pronto.
  5. Agora clique novamente no botão central do hub para ele se reconectar ao computador.
  6. Rode o programa receptor.py para receber os dados do hub e exibir no dashboard.html

Mapeamento:
  RT                  →  Motor A  frente        (0..100% → 0..+800 graus/s)
  LT                  →  Motor A  ré            (0..100% → 0..−800 graus/s)
  Analógico esquerdo X→  Motor B  direção       (−90°..+90°)
  Analógico direito  Y→  Motor E  braço contínuo(−400..+400 graus/s)
  D-pad Cima/Baixo    →  Motor E  braço fino    (+/−5° por toque)
  Botão A             →  Bip curto
  Botão B             →  Envia telemetria ao console do Pybricks IDE
  Botão X             →  LED azul
  Botão Y             →  LED verde
  LB                  →  Parada de emergência (trava todos os motores)
  RB                  →  Cancela emergência e retoma controle
  Guide (Xbox)        →  Encerra o programa

Sensores:
  Port.C — UltrasonicSensor: bloqueia avanço se obstáculo < 190 mm. LED laranja = bloqueado.
  Port.D — ColorSensor: leitura de cor, reflexão, luz ambiente e HSV.

Telemetria:
  Enviada via print() → console do Pybricks IDE (e, se conectado, ao receptor BLE).
  Além do botão B (envio sob demanda), há envio automático a 10 Hz para compatibilidade
  com o export de dataset ML/IA (vídeo a 5 FPS; 2 leituras por frame).
  Inclui: ângulos A/B/E, distância (C), cor/HSV (D), IMU (heading, pitch, roll,
  velocidade angular, aceleração).
"""

from pybricks.hubs import InventorHub
from pybricks.pupdevices import Motor, UltrasonicSensor, ColorSensor
from pybricks.iodevices import XboxController
from pybricks.parameters import Port, Direction, Button, Color
from pybricks.tools import wait

# ── Constantes ───────────────────────────────────────────────────────────────
VELOCIDADE_MAX_A = 800   # graus/s — Motor A (propulsão via RT/LT)
VELOCIDADE_MAX_E = 400   # graus/s — Motor E (braço via analógico direito Y)
ANGULO_MAX_B     = 90    # graus   — Motor B (direção, ±90° do centro)
DEAD_ZONE        = 8     # %       — zona morta dos analógicos e gatilhos
AJUSTE_DPAD      = 5     # graus   — incremento D-pad no braço (ajuste fino)
DIST_SEGURA      = 200   # mm      — distância mínima frontal; bloqueia avanço
LOOP_MS          = 20    # ms      — período do ciclo de controle (~50 Hz)
# Telemetria periódica para export ML/IA: 10 Hz = 100 ms — alinhamento com vídeo 5 FPS (2× FPS)
SENSOR_SEND_INTERVAL_MS = 100
SEND_EVERY_LOOPS        = 5       # 5 × 20 ms = 100 ms

# ── Hardware — motores ────────────────────────────────────────────────────────
hub     = InventorHub()
motor_a = Motor(Port.A)                        # propulsão (RT = frente, LT = ré)
motor_b = Motor(Port.B, Direction.CLOCKWISE)   # direção   (analógico esquerdo X)
motor_e = Motor(Port.E, Direction.CLOCKWISE)   # braço     (analógico direito Y + D-pad)

motor_b.reset_angle(0)
motor_e.reset_angle(0)

# ── Hardware — sensores (opcionais) ──────────────────────────────────────────
try:
    sensor_dist = UltrasonicSensor(Port.C)
except Exception:
    sensor_dist = None   # porta C vazia — sem proteção de obstáculo

try:
    sensor_cor = ColorSensor(Port.D)
except Exception:
    sensor_cor = None    # porta D vazia — sem leitura de cor

# ── Aguarda pareamento do controle Xbox ──────────────────────────────────────
hub.display.text("PAIR")
hub.light.on(Color.BLUE)

# XboxController() bloqueia até o controle Bluetooth ser pareado.
# Às vezes o Bluetooth do hub falha com RuntimeError: Unknown error — tentar de novo.
MAX_PAIR_ATTEMPTS = 5
PAIR_RETRY_MS = 2000
gamepad = None
for attempt in range(MAX_PAIR_ATTEMPTS):
    try:
        gamepad = XboxController()
        break
    except RuntimeError as e:
        if attempt < MAX_PAIR_ATTEMPTS - 1:
            hub.light.on(Color.ORANGE)
            wait(PAIR_RETRY_MS)
            hub.light.on(Color.BLUE)
        else:
            hub.display.text("ERR ")
            hub.light.on(Color.RED)
            raise RuntimeError("Falha ao parear controle após {} tentativas: {}".format(MAX_PAIR_ATTEMPTS, e))

hub.speaker.beep(frequency=880, duration=200)
hub.light.on(Color.GREEN)
hub.display.text("GO  ")

# ── Funções de mapeamento ─────────────────────────────────────────────────────

def dead(valor):
    """Retorna 0 se dentro da zona morta — elimina drift dos analógicos."""
    return 0 if abs(valor) < DEAD_ZONE else valor


def vel_propulsao(lt, rt):
    """RT → frente, LT → ré. Gatilhos: 0 (solto) a 100 (fundo).
    Se os dois estiverem pressionados ao mesmo tempo, RT tem prioridade.
    """
    if rt > DEAD_ZONE:
        return rt * VELOCIDADE_MAX_A // 100
    if lt > DEAD_ZONE:
        return -(lt * VELOCIDADE_MAX_A // 100)
    return 0


def ang_direcao(lx):
    """Analógico esquerdo X (−100..100) → ângulo Motor B (−90°..+90°)."""
    return dead(lx) * ANGULO_MAX_B // 100


def vel_braco(ry):
    """Analógico direito Y (−100..100) → velocidade Motor E (graus/s).
    Pybricks: −100 = para cima, +100 = para baixo — invertido para ficar intuitivo.
    """
    return dead(-ry) * VELOCIDADE_MAX_E // 100


# ── Telemetria ────────────────────────────────────────────────────────────────

def enviar_telemetria():
    """Coleta todos os dados e envia via print() ao console do Pybricks IDE."""
    print("=== TELEMETRIA ===")

    # Temperatura interna do hub (sensor IMU)
    try:
        print("TEMP:{}".format(hub.imu.temperature()))
    except Exception as err:
        print("TEMP:ERRO {}".format(err))

    # Ângulos dos motores — formato simples sem padding (evita problemas de parsing BLE)
    try:
        print("MOT-A:{} MOT-B:{} MOT-E:{}".format(
            motor_a.angle(), motor_b.angle(), motor_e.angle()
        ))
    except Exception as err:
        print("MOT:ERRO {}".format(err))

    # Sensor de distância (Port.C) — formato simples
    if sensor_dist is not None:
        try:
            print("DIST:{} mm".format(sensor_dist.distance()))
        except Exception as err:
            print("DIST:ERRO {}".format(err))

    # Sensor de cor (Port.D)
    if sensor_cor is not None:
        try:
            # Mapeamento explícito para evitar inconsistências do str(Color) no MicroPython
            _NOME = {
                Color.RED: "RED", Color.GREEN: "GREEN", Color.BLUE: "BLUE",
                Color.YELLOW: "YELLOW", Color.WHITE: "WHITE", Color.BLACK: "BLACK",
                Color.ORANGE: "ORANGE", Color.MAGENTA: "MAGENTA",
                Color.VIOLET: "VIOLET", Color.NONE: "NONE",
            }
            cor_obj  = sensor_cor.color()
            cor_nome = _NOME.get(cor_obj, "NONE")
            reflexao = sensor_cor.reflection()
            ambiente = sensor_cor.ambient()
            h, s, v  = sensor_cor.hsv()
            # Formato simples sem padding — fácil de parsear no receptor
            print("COR:{} R:{} A:{} H:{} S:{} V:{}".format(
                cor_nome, reflexao, ambiente, h, s, v
            ))
        except Exception as err:
            print("COR:ERRO {}".format(err))

    # Orientação IMU — formato simples
    try:
        heading     = hub.imu.heading()
        pitch, roll = hub.imu.tilt()
        print("IMU-ORI H:{} P:{} R:{}".format(heading, pitch, roll))
    except Exception as err:
        print("IMU-ORI:ERRO {}".format(err))

    # Velocidade angular (graus/s)
    try:
        gx, gy, gz = hub.imu.angular_velocity()
        print("IMU-GYRO X:{} Y:{} Z:{}".format(gx, gy, gz))
    except Exception as err:
        print("IMU-GYRO:ERRO {}".format(err))

    # Aceleração linear (mm/s²)
    try:
        ax, ay, az = hub.imu.acceleration()
        print("IMU-ACEL X:{} Y:{} Z:{}".format(ax, ay, az))
    except Exception as err:
        print("IMU-ACEL:ERRO {}".format(err))

    print("==================")

    # Pulso amarelo no LED confirma visualmente o envio
    hub.light.on(Color.YELLOW)
    wait(120)
    hub.light.on(Color.GREEN)


# ── Estado persistente ────────────────────────────────────────────────────────
emergencia            = False
angulo_e_abs          = 0       # posição absoluta do braço (modo D-pad)
prev_botoes           = set()   # MicroPython não tem frozenset — usar set()
loops_since_telemetria = 0      # contador para envio periódico a 10 Hz

# ── Loop de controle ──────────────────────────────────────────────────────────
while True:
    # Leitura dos analógicos
    lx, _  = gamepad.joystick_left()    # X esquerdo → direção
    _, ry  = gamepad.joystick_right()   # Y direito  → Motor C
    lt, rt = gamepad.triggers()         # gatilhos   → propulsão

    # Leitura dos botões com detecção de borda de subida
    botoes = set(gamepad.buttons.pressed())
    novos  = botoes - prev_botoes

    # Guide (botão Xbox) ── encerra o programa
    if Button.GUIDE in novos:
        motor_a.stop()
        motor_b.stop()
        motor_e.stop()
        hub.light.off()
        hub.display.text("bye ")
        wait(600)
        break

    # LB ── parada de emergência
    if Button.LB in novos:
        emergencia = True
        motor_a.brake()
        motor_b.brake()
        motor_e.brake()
        hub.light.on(Color.RED)
        hub.speaker.beep(frequency=300, duration=500)

    # RB ── cancela emergência
    if Button.RB in novos and emergencia:
        emergencia = False
        hub.light.on(Color.GREEN)
        hub.speaker.beep(frequency=660, duration=150)

    # A ── bip de confirmação
    if Button.A in novos:
        hub.speaker.beep(frequency=880, duration=120)

    # B ── envia telemetria ao console do Pybricks IDE
    if Button.B in novos:
        enviar_telemetria()

    # X ── LED azul
    if Button.X in novos:
        hub.light.on(Color.BLUE)

    # Y ── LED verde
    if Button.Y in novos:
        hub.light.on(Color.GREEN)

    # D-pad ── ajuste fino do braço (Motor E)
    if Button.UP in novos:
        angulo_e_abs = min(angulo_e_abs + AJUSTE_DPAD, ANGULO_MAX_E)
    if Button.DOWN in novos:
        angulo_e_abs = max(angulo_e_abs - AJUSTE_DPAD, 0)

    # ── Controle dos motores (somente fora de emergência) ─────────────────────
    if not emergencia:
        vel = vel_propulsao(lt, rt)

        # Verifica obstáculo frontal antes de avançar
        obstaculo = False
        if vel > 0 and sensor_dist is not None:
            try:
                if sensor_dist.distance() < DIST_SEGURA:
                    obstaculo = True
            except Exception:
                pass   # leitura falhou — permite o movimento por precaução

        # Motor A — freia ativamente se obstáculo; caso contrário aplica velocidade
        if obstaculo:
            motor_a.brake()
            hub.light.on(Color.ORANGE)
        else:
            motor_a.run(vel)
            hub.light.on(Color.GREEN)

        # Motor B — direção pelo analógico esquerdo X
        motor_b.track_target(ang_direcao(lx))

        # Motor E — analógico direito Y move continuamente; D-pad ajusta fino
        vc = vel_braco(ry)
        if vc != 0:
            motor_e.run(vc)
        else:
            motor_e.track_target(angulo_e_abs)

    prev_botoes = botoes

    # Envio periódico de telemetria (10 Hz) para export ML/IA
    loops_since_telemetria += 1
    if loops_since_telemetria >= SEND_EVERY_LOOPS:
        enviar_telemetria()
        loops_since_telemetria = 0

    wait(LOOP_MS)
