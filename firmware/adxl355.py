"""ADXL355 SPI driver for MicroPython on ESP32-C3.

Same chip as the Pi reference design, but here we drive it directly via
SPI registers — there is no kernel IIO driver to delegate to.

Datasheet: ADXL355 Rev. B. SPI mode 0, MSB-first, up to 10 MHz.
Framing: first byte is (addr << 1) | R/W (R/W = 1 for read). Multi-byte
transfers auto-increment the register address.
"""

from machine import Pin

# --- Register map (subset) -------------------------------------------------

DEVID_AD = 0x00       # expect 0xAD
DEVID_MST = 0x01      # expect 0x1D
PARTID = 0x02         # expect 0xED
TEMP2 = 0x06          # 4 MSB of 12-bit temperature
TEMP1 = 0x07          # 8 LSB of 12-bit temperature
XDATA3 = 0x08         # start of 9 consecutive XYZ bytes (20-bit signed each)
FILTER = 0x28
RANGE = 0x2C
POWER_CTL = 0x2D
RESET = 0x2F

# --- Range register values (bits [1:0]) ------------------------------------

RANGE_2G = 0x01
RANGE_4G = 0x02
RANGE_8G = 0x03

_LSB_PER_G = {
    RANGE_2G: 256_000.0,
    RANGE_4G: 128_000.0,
    RANGE_8G: 64_000.0,
}

# --- Output data rate (FILTER[3:0]); LPF corner = ODR/4 -------------------

ODR_4000 = 0x0
ODR_2000 = 0x1
ODR_1000 = 0x2
ODR_500 = 0x3
ODR_250 = 0x4
ODR_125 = 0x5
ODR_62_5 = 0x6
ODR_31_25 = 0x7
ODR_15_625 = 0x8
ODR_7_8125 = 0x9
ODR_3_90625 = 0xA


class ADXL355:
    """Driver instance. SPI bus and CS Pin are caller-owned and passed in,
    so the same code works on any MicroPython port that gives us a SPI object.

    Usage:
        from machine import SPI, Pin
        spi = SPI(1, baudrate=5_000_000, polarity=0, phase=0,
                  sck=Pin(3), mosi=Pin(7), miso=Pin(2))
        imu = ADXL355(spi, Pin(10), range_=RANGE_2G, odr=ODR_125)
        x_g, y_g, z_g, t_c = imu.read_sample()
    """

    def __init__(self, spi, cs_pin, range_=RANGE_2G, odr=ODR_125):
        self._spi = spi
        # Accept either an already-initialized Pin or a raw pin number.
        if isinstance(cs_pin, int):
            cs_pin = Pin(cs_pin, Pin.OUT, value=1)
        else:
            cs_pin.init(Pin.OUT, value=1)
        self._cs = cs_pin
        self._lsb_per_g = _LSB_PER_G[range_]

        self._verify_id()
        self._configure(range_, odr)

    # -- low-level transfers ------------------------------------------------

    def _xfer(self, tx, n_extra=0):
        """Send `tx` bytes, plus `n_extra` zero bytes; return all received bytes."""
        buf = bytearray(len(tx) + n_extra)
        for i, b in enumerate(tx):
            buf[i] = b
        self._cs(0)
        try:
            self._spi.write_readinto(buf, buf)
        finally:
            self._cs(1)
        return buf

    def _read(self, reg, n=1):
        # First byte is (addr<<1)|1 for read; that byte's slot in the rx buffer
        # is a don't-care.
        rx = self._xfer(bytes([(reg << 1) | 0x01]), n_extra=n)
        return rx[1:]

    def _write(self, reg, value):
        self._xfer(bytes([(reg << 1) & 0xFE, value & 0xFF]))

    # -- configuration ------------------------------------------------------

    def _verify_id(self):
        ids = self._read(DEVID_AD, 3)
        if (ids[0], ids[1], ids[2]) != (0xAD, 0x1D, 0xED):
            raise RuntimeError(
                "ADXL355 not detected: got DEVID_AD=0x{:02x} DEVID_MST=0x{:02x} "
                "PARTID=0x{:02x} (expected 0xAD, 0x1D, 0xED). Check SPI wiring "
                "and CS line.".format(ids[0], ids[1], ids[2])
            )

    def _configure(self, range_, odr):
        # Datasheet says RANGE / FILTER writes are cleanest with STANDBY = 1.
        self._write(POWER_CTL, 0x01)
        self._write(RANGE, range_ & 0x03)
        self._write(FILTER, odr & 0x0F)
        # Back to measurement mode.
        self._write(POWER_CTL, 0x00)

    # -- sample read --------------------------------------------------------

    def read_sample(self):
        """Return (x_g, y_g, z_g, temp_c)."""
        raw = self._read(XDATA3, 9)
        x = self._g_from_bytes(raw[0], raw[1], raw[2])
        y = self._g_from_bytes(raw[3], raw[4], raw[5])
        z = self._g_from_bytes(raw[6], raw[7], raw[8])
        thi, tlo = self._read(TEMP2, 2)
        traw = ((thi & 0x0F) << 8) | tlo
        # Datasheet: 1852 LSB at 25 °C, -9.05 LSB/°C.
        temp_c = (traw - 1852) / -9.05 + 25.0
        return x, y, z, temp_c

    def _g_from_bytes(self, b2, b1, b0):
        # 20-bit signed, MSB-first into 3 bytes; lower nibble of b0 unused.
        raw = (b2 << 12) | (b1 << 4) | (b0 >> 4)
        if raw & 0x80000:
            raw -= 0x100000
        return raw / self._lsb_per_g
