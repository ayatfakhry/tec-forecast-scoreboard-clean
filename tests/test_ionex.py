import datetime as dt
import gzip
import os

import numpy as np
import pytest
from conftest import FIX, LATS, LONS, field, ionex_text

from ionex import interp, read_day, read_maps

IGS = os.path.join(FIX, "igrg3380.10i.gz")


def test_real_igs_file_shape_epochs_and_range():
    arr, epochs, lats, lons = read_maps(IGS)
    assert arr.shape == (13, 71, 73)
    assert epochs[0] == dt.datetime(2010, 12, 4) and epochs[-1] == dt.datetime(2010, 12, 5)
    assert lats[0] == 87.5 and lats[-1] == -87.5 and lons[0] == -180 and lons[-1] == 180
    assert np.nanmin(arr) >= 0 and np.nanmax(arr) < 100      # solar minimum year


def test_real_values_match_the_text_of_the_file():
    """Read the 02:00 UTC row for latitude 30.0 straight from the text and compare."""
    lines = gzip.open(IGS, "rt").read().splitlines()
    k = next(i for i, l in enumerate(lines) if "EPOCH OF CURRENT MAP" in l and l.split()[3] == "2"
             and "TEC MAP" in lines[i - 1])
    j = next(i for i in range(k, len(lines)) if "LAT/LON1/LON2/DLON/H" in lines[i] and float(lines[i][2:8]) == 30.0)
    row = []
    for l in lines[j + 1:j + 6]:
        row += [int(x) for x in l.split()]
    arr, lats, lons = read_day(IGS)
    np.testing.assert_allclose(arr[1, list(lats).index(30.0)], np.array(row[:73]) * 0.1)


def test_rms_maps_are_not_read_as_tec():
    text = gzip.open(IGS, "rt").read()
    assert "START OF RMS MAP" in text
    assert read_maps(IGS)[0].shape[0] == text.count("START OF TEC MAP")


def test_missing_values_and_plain_text(tmp_path):
    m = np.array([field(0, h) for h in range(0, 25, 2)])
    m[3, 2, 4] = np.nan
    p = tmp_path / "x.inx"
    p.write_text(ionex_text(dt.date(2025, 1, 1), m))
    arr, lats, lons = read_day(str(p))
    assert np.isnan(arr[3, 2, 4]) and np.isfinite(arr).sum() == arr.size - 1
    np.testing.assert_allclose(np.nan_to_num(arr), np.nan_to_num(np.round(m, 1)), atol=0.051)


def test_misaligned_day_is_refused(tmp_path):
    m = np.array([field(0, h) for h in range(0, 25, 2)])
    p = tmp_path / "x.inx"
    p.write_text(ionex_text(dt.date(2025, 1, 1), m, epochs_h=[1 + 2 * k for k in range(13)]))
    with pytest.raises(ValueError):
        read_day(str(p))
    p.write_text(ionex_text(dt.date(2025, 1, 1), m[:12]))
    with pytest.raises(ValueError):
        read_day(str(p))


def test_hourly_file_is_subsampled(tmp_path):
    m = np.array([field(0, h) for h in range(25)])
    p = tmp_path / "x.inx"
    p.write_text(ionex_text(dt.date(2025, 1, 1), m, epochs_h=list(range(25))))
    arr, lats, lons = read_day(str(p))
    assert arr.shape[0] == 13
    np.testing.assert_allclose(arr[5], np.round(m[10], 1), atol=0.051)


def test_interpolation():
    arr, lats, lons = read_day(IGS)
    i, j = list(lats).index(30.0), list(lons).index(30.0)
    assert interp(arr, lats, lons, 30.0, 30.0)[3] == pytest.approx(arr[3, i, j], abs=1e-12)
    mid = interp(arr, lats, lons, 31.25, 32.5)[3]
    assert mid == pytest.approx(arr[3, i - 1:i + 1, j:j + 2].mean(), abs=1e-9)
    assert LATS[0] == 90 and LONS[0] == -180
