"""Tilt math: pitch / roll / inclination from a tri-axis accelerometer.

Pure functions; same conventions as the Pi-side host implementation so
results can be cross-checked between the two repos.
"""

import math


def tilt(x_g, y_g, z_g):
    """Return (pitch_deg, roll_deg, inclination_deg).

        pitch       = atan2(x, sqrt(y² + z²))   ±180°
        roll        = atan2(y, z)               ±180°
        inclination = acos(z / |a|)             0–180°  (0 = sensor Z-up)
    """
    mag = math.sqrt(x_g * x_g + y_g * y_g + z_g * z_g)
    if mag < 1e-9:
        return 0.0, 0.0, 0.0
    pitch = math.degrees(math.atan2(x_g, math.sqrt(y_g * y_g + z_g * z_g)))
    roll = math.degrees(math.atan2(y_g, z_g))
    z_norm = z_g / mag
    # Clamp before acos to absorb floating-point overshoot.
    if z_norm > 1.0:
        z_norm = 1.0
    elif z_norm < -1.0:
        z_norm = -1.0
    incl = math.degrees(math.acos(z_norm))
    return pitch, roll, incl
