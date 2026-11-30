import math
import os

import numpy as np
import pytest
from conftest import FIX

import klobuchar as K

ALPHA = [0.9313e-08, 0.1490e-07, -0.5960e-07, -0.1192e-06]
BETA = [0.8806e+05, 0.4915e+05, -0.1311e+06, -0.3277e+06]


def v010(al, be, lat, lon, t_utc):
    """klob_vtec of v0.1.0 (src/score.py), for one point and epoch."""
    t = (43200.0 * lon / 180.0 + t_utc) % 86400.0
    phi, lam = lat / 180.0, lon / 180.0
    phim = phi + 0.064 * math.cos((lam - 1.617) * math.pi)
    amp = max(0.0, sum(al[n] * phim ** n for n in range(4)))
    per = max(72000.0, sum(be[n] * phim ** n for n in range(4)))
    x = 2 * math.pi * (t - 50400.0) / per
    dl = 5e-9 + amp * (1 - x * x / 2 + x ** 4 / 24) if abs(x) < 1.57 else 5e-9
    return dl * 299792458.0 / 0.1624


def test_rinex2_header_of_a_real_file():
    k = K.parse_header(open(os.path.join(FIX, "brdc1180_8sats.21n")).read())
    assert k["GPSA"] == pytest.approx(ALPHA) and k["GPSB"] == pytest.approx(BETA)


def test_rinex3_header():
    text = ("GPSA   1.1176D-08 -1.4901D-08 -5.9605D-08  1.1921D-07       IONOSPHERIC CORR\n"
            "GPSB   9.0112D+04 -6.5536D+04 -1.3107D+05  4.5875D+05       IONOSPHERIC CORR\n"
            "GAL    2.5250D+01  2.3438D-01 -2.0233D-03  0.0000D+00       IONOSPHERIC CORR\n"
            "                                                            END OF HEADER\n")
    k = K.parse_header(text)
    assert k["GPSA"] == pytest.approx([1.1176e-8, -1.4901e-8, -5.9605e-8, 1.1921e-7])
    assert k["GPSB"][3] == pytest.approx(4.5875e5) and "GAL" not in k


def test_night_value_and_peak_at_14_local_time():
    night = K.NIGHT_DELAY_S * K.C / K.M_PER_TECU
    assert K.vtec(ALPHA, BETA, 30, 0, 2 * 3600) == pytest.approx(night)          # 02 local time
    phim = 30 / 180 + 0.064 * math.cos((0 - 1.617) * math.pi)
    amp = sum(ALPHA[n] * phim ** n for n in range(4))
    assert K.vtec(ALPHA, BETA, 30, 0, 14 * 3600) == pytest.approx((K.NIGHT_DELAY_S + amp) * K.C / K.M_PER_TECU)
    assert K.vtec(ALPHA, BETA, 30, 0, 13 * 3600) == pytest.approx(K.vtec(ALPHA, BETA, 30, 0, 15 * 3600))
    assert K.vtec(ALPHA, BETA, 30, 90, 8 * 3600) == pytest.approx(K.vtec(ALPHA, BETA, 30, 90, 8 * 3600 + 86400))


def test_same_numbers_as_v010_on_the_scored_points():
    from points import PTS
    g = K.vtec_grid(ALPHA, BETA, PTS, [h * 3600.0 for h in range(0, 24, 2)])
    ref = np.array([[v010(ALPHA, BETA, la, lo, h * 3600.0) for la, lo in PTS] for h in range(0, 24, 2)])
    np.testing.assert_allclose(g, ref, rtol=0, atol=1e-12)
