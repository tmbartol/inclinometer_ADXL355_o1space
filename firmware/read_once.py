"""One-shot sensor read. Run on the device via mpremote:

    mpremote run firmware/read_once.py

This is a sanity check: it confirms the SPI wiring is correct and the chip
is responding before we wire up the OLED / WiFi / calibration.
"""

from machine import Pin, SPI

from adxl355 import ADXL355, ODR_125, RANGE_2G
from tilt import tilt

# --- Pin assignments (confirm against your board's exposed pads) ----------

SCK_PIN = 3
MOSI_PIN = 7
MISO_PIN = 2
CS_PIN = 10


def main():
    spi = SPI(
        1,
        baudrate=5_000_000,
        polarity=0,
        phase=0,
        sck=Pin(SCK_PIN),
        mosi=Pin(MOSI_PIN),
        miso=Pin(MISO_PIN),
    )
    imu = ADXL355(spi, CS_PIN, range_=RANGE_2G, odr=ODR_125)

    x, y, z, t = imu.read_sample()
    pitch, roll, incl = tilt(x, y, z)
    mag = (x * x + y * y + z * z) ** 0.5

    print("X = {:+.5f} g".format(x))
    print("Y = {:+.5f} g".format(y))
    print("Z = {:+.5f} g".format(z))
    print("|a| = {:.5f} g  (should be ~1.0 at rest)".format(mag))
    print("T = {:+.1f} C".format(t))
    print("pitch = {:+.2f}  roll = {:+.2f}  incl = {:+.2f}".format(pitch, roll, incl))


main()
