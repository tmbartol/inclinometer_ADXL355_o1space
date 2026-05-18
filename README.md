# inclinometer_ADXL355_o1space

Battery-friendly inclinometer using the Analog Devices **ADXL355** 3-axis MEMS
accelerometer on an **O1Space ESP32-C3 0.42 OLED** dev board, running
**MicroPython**. Pitch / roll / inclination shown directly on the onboard
0.42″ OLED, with an optional WiFi JSON stream so a host machine can record
or visualize the samples.

This is a sibling of the Pi-based reference design at
[inclinometer_ADXL355](https://github.com/tmbartol/inclinometer_ADXL355).
Same sensor, very different host.

## Hardware

- **O1Space ESP32-C3 0.42 OLED dev board** — ESP32-C3 (RISC-V, 160 MHz),
  built-in 72×40 SSD1306 OLED on internal I²C (SDA=GPIO5, SCL=GPIO6),
  BOOT button on GPIO9, USB-C.
- **Analog Devices ADXL355** breakout, wired via SPI.

### Wiring (provisional — confirm against your board's exposed pads)

| ADXL355 pin | ESP32-C3 GPIO |
|-------------|---------------|
| VDD (3.3 V) | 3V3           |
| GND         | GND           |
| /CS         | GPIO10        |
| SCLK        | GPIO3         |
| MOSI        | GPIO7         |
| MISO        | GPIO2         |

The OLED's internal I²C pins (GPIO5/6) are intentionally avoided.

## Software stack

- **MicroPython** for ESP32_GENERIC_C3 (use the official build from
  `https://micropython.org/download/ESP32_GENERIC_C3/`).
- **No on-device package management** — firmware modules live as flat `.py`
  files in the device's root, deployed via `mpremote`.
- **Host tooling** managed by **uv**: `mpremote` for deploy/REPL, `ruff` for
  lint. Nothing else is needed.

## Layout

```
firmware/                code that ships to the device (gets copied to /)
  adxl355.py             SPI driver (talks to the chip via registers)
  tilt.py                pitch / roll / inclination math
  read_once.py           one-shot sanity demo
  secrets.py             (gitignored) WiFi creds — see secrets.py.example
  secrets.py.example     template for secrets.py
lib/                     third-party MicroPython modules (e.g. ssd1306.py)
scripts/                 host-side helpers
  deploy.py              `mpremote cp` everything in firmware/ + lib/
```

Features still to wire up (see open work in [CLAUDE.md](CLAUDE.md), which is
gitignored): OLED display, BOOT-button-driven calibration, WiFi JSON stream,
bubble-level visualization.

## First-time setup

1. Flash MicroPython to the board (one time):
   ```bash
   uv sync                              # installs mpremote etc.
   # Hold BOOT, plug USB, release BOOT to enter download mode.
   # Replace the .bin path with the build you downloaded.
   uv run python -m esptool --chip esp32c3 erase-flash
   uv run python -m esptool --chip esp32c3 --baud 460800 write_flash 0 ~/Downloads/ESP32_GENERIC_C3-*.bin
   ```
2. Verify the REPL is alive:
   ```bash
   uv run mpremote repl
   # Ctrl-x to exit.
   ```
3. Copy WiFi creds template into place and edit:
   ```bash
   cp firmware/secrets.py.example firmware/secrets.py
   $EDITOR firmware/secrets.py
   ```
4. Deploy the firmware:
   ```bash
   uv run python scripts/deploy.py
   ```

## Running

One-shot sensor read (good for confirming the SPI wiring):

```bash
uv run mpremote run firmware/read_once.py
```

Expected output (sensor at rest, roughly level):

```
X = +0.00xxx g
Y = +0.00xxx g
Z = +0.99xxx g
|a| = 1.00xxx g
T = +30.x C
pitch = +x.xx°  roll = +x.xx°  incl = +x.xx°
```

If you get `RuntimeError: ADXL355 not detected`, the SPI wiring or CS line
is wrong.
