"""Compare this repository's IONEX reader and Klobuchar model with RTKLIB's (run by run.sh).

Usage: python compare.py NODES.csv KLOB.csv
"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np  # noqa: E402

import klobuchar  # noqa: E402
from ionex import read_maps  # noqa: E402

ALPHA = [0.9313E-08, 0.1490E-07, -0.5960E-07, -0.1192E-06]
BETA = [0.8806E+05, 0.4915E+05, -0.1311E+06, -0.3277E+06]


def nodes(path):
    arr, epochs, lats, lons = read_maps(os.path.join(ROOT, "tests", "fixtures", "igrg3380.10i.gz"))
    hours = [(e - epochs[0]).total_seconds() / 3600 for e in epochs]
    worst, n = 0.0, 0
    for r in csv.DictReader(open(path)):
        k = hours.index(float(r["epoch_h"]))
        i, j = list(lats).index(float(r["lat"])), list(lons).index(float(r["lon"]))
        ours = arr[k, i, j]
        theirs = float(r["tecu"])
        if theirs > 900 or np.isnan(ours):          # missing value in either reader
            assert theirs > 900 and np.isnan(ours), (r, ours)
            continue
        worst, n = max(worst, abs(ours - theirs)), n + 1
    print(f"IONEX grid nodes: {n} values compared, largest difference {worst:.3f} TECU")
    return worst < 0.051


def klob(path):
    worst, n = 0.0, 0
    for r in csv.DictReader(open(path)):
        ours = klobuchar.vertical_delay_s(ALPHA, BETA, float(r["lat"]), float(r["lon"]), float(r["sec_of_day"])) * klobuchar.C
        theirs = float(r["delay_m"])
        worst, n = max(worst, abs(ours - theirs) / theirs), n + 1
    # RTKLIB at 90 deg elevation still applies its slant factor (1.0004) and a pierce-point shift of about 0.08 deg
    print(f"Klobuchar: {n} values compared, largest relative difference {100 * worst:.2f}% (RTKLIB uses a 0.04% slant factor at zenith)")
    return worst < 0.01


if __name__ == "__main__":
    ok = nodes(sys.argv[1]) & klob(sys.argv[2])
    print("OK: both agree with RTKLIB" if ok else "DIFFERENCE FOUND: see the numbers above")
    sys.exit(0 if ok else 1)
