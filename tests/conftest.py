import datetime as dt
import gzip
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
FIX = os.path.join(ROOT, "tests", "fixtures")

LATS = np.arange(90.0, -90.1, -15.0)
LONS = np.arange(-180.0, 180.1, 30.0)


def ionex_text(day, maps, exponent=-1, epochs_h=None):
    """Minimal IONEX 1.0 text with the given maps (n, nlat, nlon) in TECU on LATS x LONS."""
    epochs_h = epochs_h if epochs_h is not None else [2 * k for k in range(len(maps))]
    out = [f"{'1.0':>8s}            IONOSPHERE MAPS     GPS".ljust(60) + "IONEX VERSION / TYPE",
           f"{exponent:6d}".ljust(60) + "EXPONENT", "".ljust(60) + "END OF HEADER"]
    for k, (m, h) in enumerate(zip(maps, epochs_h)):
        t = dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=h)
        out.append(f"{k + 1:6d}".ljust(60) + "START OF TEC MAP")
        out.append("".join(f"{x:6d}" for x in (t.year, t.month, t.day, t.hour, t.minute, t.second)).ljust(60) + "EPOCH OF CURRENT MAP")
        for i, la in enumerate(LATS):
            out.append(f"  {la:6.1f}{LONS[0]:6.1f}{LONS[-1]:6.1f}{30.0:6.1f}{450.0:6.1f}".ljust(60) + "LAT/LON1/LON2/DLON/H")
            vals = [9999 if np.isnan(v) else int(round(v / 10.0 ** exponent)) for v in m[i]]
            for s in range(0, len(vals), 16):
                out.append("".join(f"{v:5d}" for v in vals[s:s + 16]))
        out.append(f"{k + 1:6d}".ljust(60) + "END OF TEC MAP")
    out.append("".ljust(60) + "END OF FILE")
    return "\n".join(out) + "\n"


def field(day_index, epoch_h, scale=1.0):
    """A smooth synthetic VTEC field (TECU) on LATS x LONS for one epoch."""
    la, lo = np.meshgrid(LATS, LONS, indexing="ij")
    lt = (epoch_h + lo / 15.0) % 24
    return scale * (8 + 25 * np.cos(np.radians(la)) ** 2 * np.clip(np.cos((lt - 14) / 24 * 2 * np.pi), 0, None)
                    + 0.05 * day_index)


def write_days(folder, start, n, maker=None):
    os.makedirs(folder, exist_ok=True)
    for k in range(n):
        d = start + dt.timedelta(k)
        maps = np.array([maker(k, h) if maker else field(k, h) for h in range(0, 25, 2)])
        with gzip.open(os.path.join(folder, f"{d.year}{d.timetuple().tm_yday:03d}.INX.gz"), "wt") as fh:
            fh.write(ionex_text(d, maps))


@pytest.fixture
def fix():
    return FIX
