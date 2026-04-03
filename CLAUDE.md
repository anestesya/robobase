# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this directory.

## Role

Pybricks firmware that runs **directly on the Robobase** (not on the PC). Reads sensors, drives motors, and sends telemetry via `print()` → BLE STDIO characteristic (`c5f50002`) → receptor.

## Files

| File | Use case |
|------|----------|
| `hub-controller/xbox-one.py` | Full control — Xbox controller + telemetry |
| `hub-controller/hub-telemetry.py` | Telemetry-only — no controller, motors in brake mode |

## How to Deploy

1. Open [Pybricks IDE](https://code.pybricks.com) (web browser)
2. Connect Robobase via USB or BLE
3. Flash Pybricks firmware (3.3+) if not already installed
4. Open the `.py` file and click Run
5. Disconnect USB, reconnect hub to PC (BLE) — receptor will pick up the STDIO stream

## Hardware Layout (both firmwares)

| Port | Device | Role |
|------|--------|------|
| A | `Motor` | Propulsion (forward / backward) |
| B | `Motor(CLOCKWISE)` | Steering (−90° … +90°) |
| C | `UltrasonicSensor` | Distance — blocks forward if < 200 mm |
| D | `ColorSensor` | Color / reflection / HSV |
| E | `Motor(CLOCKWISE)` | Arm (continuous + D-pad fine adjust) |
| Hub | `InventorHub()` | IMU (heading, pitch, roll, gyro, accel) |

Sensors C and D are **optional** — detected at startup with `try/except`. Missing sensors are skipped silently.

## `xbox-one.py` — Controller Mapping

| Input | Action |
|-------|--------|
| RT (right trigger) | Motor A forward (0–100% → 0–800 °/s) |
| LT (left trigger) | Motor A backward |
| Left analog X | Motor B steering (±90°) |
| Right analog Y | Motor E arm continuous (±400 °/s) |
| D-pad Up / Down | Motor E arm fine ±5° |
| LB | Emergency stop (all motors brake, LED red) |
| RB | Cancel emergency, resume |
| B | Send telemetry on demand |
| A / X / Y | Beep / LED blue / LED green |
| Guide (Xbox) | Shutdown |

**Compatible controllers:** Xbox One Rev 2+, Xbox Series S/X, Xbox Elite 2.
**Not compatible:** Xbox One Rev 1, Xbox Elite 1st gen.

**Pairing:** hold controller pairing button ~3 s → Hub displays "PAIR" with blue LED → LED green + beep when connected.

## `hub-telemetry.py` — Telemetry-only Mode

Motors remain in brake (safe) mode. Telemetry loop runs at 10 Hz automatically — no controller required. Useful for remote data collection or when no Xbox controller is available.

## Telemetry Protocol

Sent via `print()` at **10 Hz** (100 ms interval, aligns 2 readings per 5 FPS video frame).

| Message | Format | Example |
|---------|--------|---------|
| Temperature | `TEMP:{°C}` | `TEMP:24.5` |
| Motors | `MOT-A:{°} MOT-B:{°} MOT-E:{°}` | `MOT-A:120 MOT-B:-45 MOT-E:0` |
| Distance | `DIST:{mm} mm` | `DIST:235 mm` |
| Color | `COR:{name} R:{refl} A:{ambient} H:{hue} S:{sat} V:{val}` | `COR:RED R:72 A:15 H:0.0 S:100 V:80` |
| IMU orientation | `IMU-ORI:{heading} {pitch} {roll}` | |
| IMU gyro | `IMU-GYRO:{x} {y} {z}` (°/s) | |
| IMU accel | `IMU-ACEL:{x} {y} {z}` (mm/s²) | |

Parsed by `python/libs/receptor-core/receptor_core/parser.py`.

## Key Constants

```python
VELOCIDADE_MAX_A    = 800    # Motor A max speed (°/s)
VELOCIDADE_MAX_E    = 400    # Motor E max speed (°/s)
ANGULO_MAX_B        = 90     # Motor B max angle (±°)
DEAD_ZONE           = 8      # Analog dead zone (%)
DIST_SEGURA         = 200    # Obstacle threshold (mm)
LOOP_MS             = 20     # Control loop period → 50 Hz
SENSOR_SEND_INTERVAL_MS = 100  # Telemetry rate → 10 Hz
MAX_PAIR_ATTEMPTS   = 5      # BLE pairing retry limit
```

## Workflow

- There is no automated test suite — deploy via Pybricks IDE and observe output directly on the hub
- After any telemetry format change, verify the raw `print()` lines match the exact format in the **Telemetry Protocol** table — the parser does string matching
- After any telemetry format change, also update `python/libs/receptor-core/receptor_core/parser.py` and run `pytest python/libs/receptor-core/tests/` to confirm parsing still works
- After motor or sensor changes, run `hub-telemetry.py` first (no controller needed) to validate sensor reads and telemetry output before testing with the Xbox controller
- After changes to the obstacle or emergency logic, walk the state machine manually: Normal → trigger obstacle → confirm brake → clear → confirm resume

## Code Style

- Define all tunable values as UPPER_CASE constants at the top of the file — never embed magic numbers inline in the control loop
- Detect optional hardware at startup with `try/except` and a boolean flag (e.g. `sensor_dist = None`); check the flag before every use
- Keep functions small and single-purpose: one function per physical action (e.g. `dead()`, `vel_propulsao()`, `ang_direcao()`)
- Use a counter-based telemetry gate (`loops_since_telemetria`) to send at 10 Hz without a blocking second `wait()` call
- Wrap every sensor read in `try/except` — print `TYPE:ERRO` as the fallback value so the parser can detect and skip the bad reading
- Telemetry lines must match the exact format in the protocol table — the parser does string matching, not regex

## Docs

Detailed robot-control documentation is in `docs/robot-control/`:
- `mapping.md` — full control mapping with deadzone details
- `state-machine.md` — firmware states (PAIRING → NORMAL → OBSTACLE → EMERGENCY → SHUTDOWN)
- `telemetry.md` — complete telemetry protocol and transmission chain
- `safety.md` — emergency stop, obstacle protection, safe shutdown
- `pairing.md` — step-by-step controller pairing procedure
- `troubleshooting.md` — pairing, motor, sensor, and telemetry issues
