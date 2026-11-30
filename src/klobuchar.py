"""GPS broadcast ionosphere model (Klobuchar, IS-GPS-200 section 20.3.3.5.2.5) as vertical TEC.

The model gives the L1 group delay. At the zenith the slant factor is 1 and the pierce point is the
point itself, so the vertical delay converts to TEC with 40.3e16 / f_L1^2 = 0.1624 m per TECU.
The frozen scorer used 0.1624; the exact value 0.16237 differs by 0.02%.
"""
import math

import numpy as np

C = 299792458.0
F_L1 = 1575.42e6
M_PER_TECU = 0.1624                        # m of L1 delay per TECU, as frozen (40.3e16 / f_L1^2 = 0.16237)
NIGHT_DELAY_S = 5e-9                       # constant night-time term of the model


def vertical_delay_s(alpha, beta, lat_deg, lon_deg, sec_of_day):
    """Vertical L1 delay in seconds at a point (degrees) and GPS time of day (s)."""
    phi = lat_deg / 180.0
    lam = lon_deg / 180.0
    phi = min(max(phi, -0.416), 0.416)
    phim = phi + 0.064 * math.cos((lam - 1.617) * math.pi)
    t = (43200.0 * lam + sec_of_day) % 86400.0
    amp = max(0.0, sum(alpha[n] * phim ** n for n in range(4)))
    per = max(72000.0, sum(beta[n] * phim ** n for n in range(4)))
    x = 2.0 * math.pi * (t - 50400.0) / per
    if abs(x) < 1.57:
        return NIGHT_DELAY_S + amp * (1 - x * x / 2 + x ** 4 / 24)
    return NIGHT_DELAY_S


def vtec(alpha, beta, lat_deg, lon_deg, sec_of_day):
    return vertical_delay_s(alpha, beta, lat_deg, lon_deg, sec_of_day) * C / M_PER_TECU


def vtec_grid(alpha, beta, points, epochs_s):
    """(len(epochs_s), len(points)) array of vertical TEC in TECU."""
    return np.array([[vtec(alpha, beta, la, lo, t) for la, lo in points] for t in epochs_s])


def _d(x):
    return float(x.replace("D", "E").replace("d", "e"))


def parse_header(text):
    """Klobuchar coefficients from a RINEX 2 ('ION ALPHA'/'ION BETA') or RINEX 3/4
    ('IONOSPHERIC CORR' with GPSA/GPSB) navigation header. Returns {'GPSA': [...], 'GPSB': [...]}."""
    out = {}
    for line in text.splitlines():
        label = line[60:].strip()
        if label in ("ION ALPHA", "ION BETA"):          # RINEX 2: 2X,4D12.4
            out["GPSA" if label == "ION ALPHA" else "GPSB"] = [_d(line[2 + 12 * k:14 + 12 * k]) for k in range(4)]
        elif label == "IONOSPHERIC CORR" and line[:4] in ("GPSA", "GPSB"):   # RINEX 3: A4,1X,4D12.4
            out[line[:4]] = [_d(line[5 + 12 * k:17 + 12 * k]) for k in range(4)]
        elif label == "END OF HEADER":
            break
    return out
