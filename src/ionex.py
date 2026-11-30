"""Read IONEX global ionosphere maps (TEC maps only; RMS and height maps are skipped).

read_maps returns every TEC map with its epoch; read_day checks that a daily file holds the expected
2-hourly maps starting at 00:00 and returns them in the layout the scorer uses.
"""
import datetime as dt
import gzip

import numpy as np


def _open(path):
    with open(path, "rb") as fh:
        magic = fh.read(2)
    if magic == b"\x1f\x8b":
        return gzip.open(path, "rt", errors="replace")
    return open(path, "rt", errors="replace")


def read_maps(path):
    """Return (maps, epochs, lats, lons): maps (n, nlat, nlon) in TECU with NaN for missing values,
    epochs as datetimes, lats in file order (normally north to south), lons ascending."""
    with _open(path) as fh:
        lines = fh.read().splitlines()
    exp, maps, epochs, cur, cur_epoch, lons = -1, [], [], None, None, None
    i = 0
    while i < len(lines):
        line = lines[i]
        label = line[60:].strip()
        if label == "EXPONENT":
            exp = int(line[:6])
        elif label == "START OF TEC MAP":
            cur, cur_epoch = {}, None
        elif label == "END OF TEC MAP":
            if cur is None or cur_epoch is None:
                raise ValueError(f"{path}: TEC map without epoch near line {i + 1}")
            maps.append(cur)
            epochs.append(cur_epoch)
            cur = None
        elif cur is not None and label == "EPOCH OF CURRENT MAP":
            y, mo, d, h, mi, s = (int(x) for x in line[:36].split())
            cur_epoch = dt.datetime(y, mo, d) + dt.timedelta(hours=h, minutes=mi, seconds=s)
        elif cur is not None and label == "LAT/LON1/LON2/DLON/H":
            lat, lon1, lon2, dlon = (float(line[k:k + 6]) for k in (2, 8, 14, 20))
            n = int(round((lon2 - lon1) / dlon)) + 1
            vals = []
            while len(vals) < n:
                i += 1
                vals += [int(x) for x in lines[i].split()]
            row = np.array(vals[:n], dtype=float)
            row[row == 9999] = np.nan
            cur[lat] = row * 10.0 ** exp
            lons = np.linspace(lon1, lon2, n) if lon1 < lon2 else np.linspace(lon2, lon1, n)
            if lon1 > lon2:
                cur[lat] = cur[lat][::-1]
        i += 1
    if not maps:
        raise ValueError(f"{path}: no TEC maps")
    lats = list(maps[0].keys())
    arr = np.array([[m[la] for la in lats] for m in maps])
    return arr, epochs, np.array(lats), lons


def read_day(path, n_expected=13, interval_h=2):
    """Daily file: return (arr, lats, lons) with lats north to south and the n_expected maps at 00:00,
    02:00, ... of the file's day. Files with a finer interval (for example 1-hourly rapid maps) are
    subsampled. Raises if any of those epochs is missing, since a gap would shift every epoch."""
    arr, epochs, lats, lons = read_maps(path)
    day0 = dt.datetime.combine(epochs[0].date(), dt.time())
    want = [day0 + dt.timedelta(hours=interval_h * k) for k in range(n_expected)]
    pos = {t: k for k, t in enumerate(epochs)}
    if any(t not in pos for t in want):
        raise ValueError(f"{path}: does not hold the {n_expected} maps every {interval_h} h from 00:00 "
                         f"(found {len(epochs)} maps starting {epochs[0]})")
    order = np.argsort(-lats)
    return arr[[pos[t] for t in want]][:, order], lats[order], lons


def interp(arr, lats, lons, lat, lon):
    """Bilinear interpolation on the grid (lats north to south, lons ascending) for the last two axes."""
    la = np.interp(-lat, -lats, np.arange(len(lats)))
    lo = np.interp(lon, lons, np.arange(len(lons)))
    a, b = int(np.floor(la)), int(np.floor(lo))
    a2, b2 = min(a + 1, len(lats) - 1), min(b + 1, len(lons) - 1)
    fa, fb = la - a, lo - b
    return (arr[..., a, b] * (1 - fa) * (1 - fb) + arr[..., a2, b] * fa * (1 - fb)
            + arr[..., a, b2] * (1 - fa) * fb + arr[..., a2, b2] * fa * fb)
