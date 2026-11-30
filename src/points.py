"""The 12 fixed grid points of PROTOCOL.md, and a compact per-point table of the maps.

Interpolating the daily IONEX files once at the 12 points gives a small table (12 epochs x 12 points per
day) that is enough to score every model. Keeping it in the repository lets anyone rescore without
downloading the maps again.

Usage: python src/points.py DATA_DIR START END OUT.csv.gz
"""
import csv
import datetime as dt
import gzip
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from ionex import interp, read_day  # noqa: E402

PTS = [(0, 31), (15, 31), (30, 31), (45, 31), (60, 31), (-30, 31), (30, -9), (30, 75), (0, -60),
       (30, -100), (45, 10), (-15, 135)]
EPOCHS_H = list(range(0, 24, 2))
BANDS = {   # by |latitude|; v0.1.0 put the 30S point into the low band by mistake
    "low (|lat| <= 15)": [i for i, (la, _) in enumerate(PTS) if abs(la) <= 15],
    "mid (|lat| 30 to 45)": [i for i, (la, _) in enumerate(PTS) if 30 <= abs(la) <= 45],
    "high (60N)": [i for i, (la, _) in enumerate(PTS) if abs(la) == 60],
}
BANDS_V010 = {"low (|lat|<=15)": [0, 1, 5, 8, 11], "mid (30-45)": [2, 3, 6, 7, 9, 10], "high (60N)": [4]}


def point_name(i):
    la, lo = PTS[i]
    return f"{abs(la)}{'N' if la >= 0 else 'S'} {abs(lo)}{'E' if lo >= 0 else 'W'}"


def ionex_path(data_dir, d):
    return os.path.join(data_dir, f"{d.year}{d.timetuple().tm_yday:03d}.INX.gz")


def day_points(path):
    """(12 epochs, 12 points) VTEC in TECU from one daily IONEX file."""
    arr, lats, lons = read_day(path)
    return np.stack([interp(arr[:12], lats, lons, la, lo) for la, lo in PTS], axis=-1)


def extract(data_dir, start, end, out):
    d, missing, rows = start, [], 0
    with gzip.open(out, "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "epoch_h", "point", "lat", "lon", "vtec_tecu"])
        while d <= end:
            p = ionex_path(data_dir, d)
            try:
                v = day_points(p)
            except (OSError, ValueError) as e:
                missing.append((d.isoformat(), str(e)))
                d += dt.timedelta(1)
                continue
            for ie, h in enumerate(EPOCHS_H):
                for ip, (la, lo) in enumerate(PTS):
                    w.writerow([d.isoformat(), h, ip, la, lo, "" if np.isnan(v[ie, ip]) else f"{v[ie, ip]:.4f}"])
                    rows += 1
            d += dt.timedelta(1)
    return rows, missing


def load_points(path):
    """{date: (12, 12) array} from a table written by extract()."""
    out = {}
    with gzip.open(path, "rt") as fh:
        for r in csv.DictReader(fh):
            d = dt.date.fromisoformat(r["date"])
            a = out.setdefault(d, np.full((12, len(PTS)), np.nan))
            a[EPOCHS_H.index(int(r["epoch_h"])), int(r["point"])] = float(r["vtec_tecu"]) if r["vtec_tecu"] else np.nan
    return out


if __name__ == "__main__":
    data_dir, a, b, out = sys.argv[1], dt.date.fromisoformat(sys.argv[2]), dt.date.fromisoformat(sys.argv[3]), sys.argv[4]
    rows, missing = extract(data_dir, a, b, out)
    print(f"{rows} rows written to {out}; {len(missing)} days missing", missing[:5])
