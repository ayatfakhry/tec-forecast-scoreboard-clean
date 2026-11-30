import datetime as dt
import functools
import json
import math

import numpy as np
import pytest
from conftest import field, write_days

import models
import score
from ionex import interp, read_day
from points import BANDS, PTS, extract, ionex_path

START = dt.date(2025, 1, 1)
KL = {"GPSA": [0.9313e-08, 0.1490e-07, -0.5960e-07, -0.1192e-06], "GPSB": [0.8806e+05, 0.4915e+05, -0.1311e+06, -0.3277e+06]}


def noisy(k, h):
    rng = np.random.default_rng(1000 * k + h)
    return field(k, h, scale=1 + 0.3 * math.sin(k / 5)) + rng.normal(0, 1.5, field(0, 0).shape).clip(-4, 4) + 4


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    folder = tmp_path_factory.mktemp("data")
    write_days(str(folder), START, 80, noisy)
    kl = {score.doy_key(START + dt.timedelta(k)): KL for k in range(80)}
    return str(folder), kl


def v010_run(data, kl, start, end):
    """The scoring loop of v0.1.0 src/score.py, kept here to prove the frozen numbers did not move."""
    @functools.lru_cache(maxsize=None)
    def load(d):
        a, la, lo = read_day(ionex_path(data, d))
        return np.stack([interp(a[:12], la, lo, p[0], p[1]) for p in PTS], axis=-1)

    def klob_vtec(d):
        k = kl[score.doy_key(d)]; al, be = k["GPSA"], k["GPSB"]
        out = np.zeros((12, len(PTS)))
        for ie in range(12):
            for ip, (lat, lon) in enumerate(PTS):
                t = (43200.0 * lon / 180.0 + ie * 7200.0) % 86400.0
                phi, lam = lat / 180.0, lon / 180.0
                phim = phi + 0.064 * math.cos((lam - 1.617) * math.pi)
                amp = max(0.0, sum(al[n] * phim ** n for n in range(4)))
                per = max(72000.0, sum(be[n] * phim ** n for n in range(4)))
                x = 2 * math.pi * (t - 50400.0) / per
                dl = 5e-9 + amp * (1 - x * x / 2 + x ** 4 / 24) if abs(x) < 1.57 else 5e-9
                out[ie, ip] = dl * 299792458.0 / 0.1624
        return out
    d0, d1 = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    err = {m: [] for m in ["persistence", "climatology", "klobuchar", "blend"]}; days = []
    d = d0
    while d <= d1:
        D = d - dt.timedelta(1)
        hist = np.stack([load(D - dt.timedelta(i)) for i in range(27)])
        truth = load(d)
        pers = hist[0]; clim = np.median(hist, axis=0)
        ratio = float(np.clip(np.nanmean(hist[0]) / np.nanmean(clim), 0.5, 2.0))
        fc = {"persistence": pers, "climatology": clim, "klobuchar": klob_vtec(d), "blend": clim * ratio}
        for m in fc: err[m].append(fc[m] - truth)
        days.append(d.isoformat()); d += dt.timedelta(1)
    E = {m: np.array(v) for m, v in err.items()}
    rng = np.random.default_rng(0)
    nd = len(days); blocks = [(s, min(s + 7, nd)) for s in range(0, nd, 7)]
    def rmse(a): return float(np.sqrt(np.nanmean(a ** 2)))
    base = E["persistence"]
    boot = [np.concatenate([np.arange(*blocks[i]) for i in rng.integers(0, len(blocks), len(blocks))]) for _ in range(1000)]
    res = {}
    for m, e in E.items():
        r = {"rmse": rmse(e), "mae": float(np.nanmean(np.abs(e))), "bias": float(np.nanmean(e))}
        bs = [rmse(e[i]) for i in boot]; r["rmse_ci95"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
        r["skill_vs_persistence"] = 1 - r["rmse"] / rmse(base)
        sk = [1 - rmse(e[i]) / rmse(base[i]) for i in boot]; r["skill_ci95"] = [float(np.percentile(sk, 2.5)), float(np.percentile(sk, 97.5))]
        res[m] = r
    return res


def test_frozen_numbers_identical_to_v010(world):
    data, kl = world
    new = score.run("2025-01-28", "2025-03-21", "t", score.Source(data), kl)
    old = v010_run(data, kl, "2025-01-28", "2025-03-21")
    for m in models.FROZEN:
        for k in ("rmse", "mae", "bias", "rmse_ci95", "skill_vs_persistence", "skill_ci95"):
            assert new["models"][m][k] == old[m][k], (m, k)
    assert new["days"] == 53 and not new["skipped_days"]


def test_point_table_gives_the_same_scores(world, tmp_path):
    data, kl = world
    rows, missing = extract(data, START, START + dt.timedelta(79), str(tmp_path / "p.csv.gz"))
    assert rows == 80 * 144 and not missing
    a = score.run("2025-01-28", "2025-03-21", "t", score.Source(data), kl)
    b = score.run("2025-01-28", "2025-03-21", "t", score.Source(points=str(tmp_path / "p.csv.gz")), kl)
    for m in models.FROZEN:
        assert b["models"][m]["rmse"] == pytest.approx(a["models"][m]["rmse"], abs=1e-3)


def test_forecasts_never_see_the_target_day(world, tmp_path):
    """Changing the truth map of one day must change only that day's errors, by exactly the change."""
    data, kl = world
    src = score.Source(data)
    d = dt.date(2025, 2, 10)
    base = score.run(d.isoformat(), d.isoformat(), "t", src, kl)
    poisoned = score.Source(data)
    poisoned.cache[d] = src(d) + 5.0
    r = score.run(d.isoformat(), d.isoformat(), "t", poisoned, kl)
    for m in models.FROZEN:
        assert r["models"][m]["bias"] == pytest.approx(base["models"][m]["bias"] - 5.0)


def test_missing_days_are_skipped_and_listed(world, tmp_path):
    data, kl = world
    src = score.Source(data)
    src.cache[dt.date(2025, 2, 10)] = None
    r = score.run("2025-02-05", "2025-02-15", "t", src, kl)
    reasons = {s["date"]: s["reason"] for s in r["skipped_days"]}
    assert reasons["2025-02-10"] == "no truth map" and reasons["2025-02-11"] == "history incomplete"
    assert r["days"] == 11 - len(reasons)


def test_constant_maps_give_zero_error_for_persistence_and_blend(tmp_path):
    write_days(str(tmp_path), START, 30, lambda k, h: field(0, h))
    kl = {score.doy_key(START + dt.timedelta(k)): KL for k in range(30)}
    r = score.run("2025-01-28", "2025-01-30", "t", score.Source(str(tmp_path)), kl)
    for m in ("persistence", "climatology", "blend"):
        assert r["models"][m]["rmse"] < 1e-9


def test_bands_by_absolute_latitude():
    lat = {b: sorted({abs(PTS[i][0]) for i in ix}) for b, ix in BANDS.items()}
    assert lat == {"low (|lat| <= 15)": [0, 15], "mid (|lat| 30 to 45)": [30, 45], "high (60N)": [60]}
    assert sorted(sum(BANDS.values(), [])) == list(range(12))


def test_exploratory_and_extra_models_are_marked_post_hoc(world, tmp_path):
    data, kl = world
    r = score.run("2025-01-28", "2025-02-05", "t", score.Source(data), kl, exploratory=True,
                  extra={"copy": data + "/{y}{doy}.INX.gz"})
    assert [m for m, v in r["models"].items() if v["post_hoc"]] == ["recurrence27", "mean3", "copy"]
    assert r["models"]["copy"]["rmse"] < 1e-9           # an external "forecast" equal to the truth


def test_kp_classes(world, tmp_path):
    data, kl = world
    kp = tmp_path / "kp.txt"
    lines = ["#YYY MM DD hh.h hh._m        days      days_m     Kp   ap  D"]
    for k in range(80):
        d = START + dt.timedelta(k)
        for h in range(8):
            v = 5.333 if (k % 10 == 0 and h == 3) else 1.0 + 3 * (k % 10 == 5)
            lines.append(f"{d.year} {d.month:02d} {d.day:02d} {3 * h:04.1f} {3 * h + 1.5:05.2f} 0 0 {v:6.3f} 7 1")
    kp.write_text("\n".join(lines) + "\n")
    r = score.run("2025-01-28", "2025-03-21", "t", score.Source(data), kl, kp=score.read_kp(str(kp)))
    c = r["by_activity"]["classes"]
    assert c["storm (Kp >= 5)"]["days"] == 5 and c["active (4 <= Kp < 5)"]["days"] == 5
    assert c["quiet (Kp < 4)"]["days"] == r["days"] - 10 and r["by_activity"]["post_hoc"]


def test_command_line_keeps_the_v010_form(world, tmp_path):
    data, kl = world
    (tmp_path / "klob2025.json").write_text(json.dumps(kl))
    out = tmp_path / "r.json"
    score.main(["2025-01-28", "2025-02-03", "cli", str(out), "--data", data, "--klob", str(tmp_path / "klob2025.json")])
    r = json.load(open(out))
    assert r["label"] == "cli" and r["days"] == 7 and r["version"] == score.VERSION


def test_forecasts_can_come_from_other_maps(world, tmp_path):
    """Forecast inputs from a second set of maps (as with rapid maps) while the truth stays the same."""
    data, kl = world
    write_days(str(tmp_path), START, 80, lambda k, h: noisy(k, h) + 1.0)     # inputs biased by +1 TECU
    a = score.run("2025-01-28", "2025-02-20", "t", score.Source(data), kl)
    b = score.run("2025-01-28", "2025-02-20", "t", score.Source(data), kl, history=score.Source(str(tmp_path)))
    assert b["models"]["persistence"]["bias"] == pytest.approx(a["models"]["persistence"]["bias"] + 1.0, abs=0.06)
    assert b["models"]["klobuchar"]["rmse"] == a["models"]["klobuchar"]["rmse"]
    assert b["forecast_input"] != a["forecast_input"]


def test_point_table_from_two_real_igs_days(tmp_path, fix):
    """Real maps of 4 and 5 December 2010 through the extraction, as the pipeline stores them."""
    import os
    import shutil
    from points import day_points, load_points
    for doy in (338, 339):
        shutil.copy(os.path.join(fix, f"igrg{doy}0.10i.gz"), tmp_path / f"2010{doy}.INX.gz")
    rows, missing = extract(str(tmp_path), dt.date(2010, 12, 4), dt.date(2010, 12, 6), str(tmp_path / "p.csv.gz"))
    assert rows == 2 * 144 and [m[0] for m in missing] == ["2010-12-06"]
    t = load_points(str(tmp_path / "p.csv.gz"))
    np.testing.assert_allclose(t[dt.date(2010, 12, 5)], day_points(str(tmp_path / "2010339.INX.gz")), atol=1e-4)
    day_to_day = np.sqrt(np.mean((t[dt.date(2010, 12, 5)] - t[dt.date(2010, 12, 4)]) ** 2))
    assert 0.1 < day_to_day < 5.0          # quiet solar-minimum days: persistence error of a few TECU at most


def test_pairwise_skill(world):
    data, kl = world
    r = score.run("2025-01-28", "2025-03-21", "t", score.Source(data), kl, exploratory=True,
                  pairs=[("mean3", "blend"), ("blend", "persistence")])
    p = r["pairwise_skill"]
    assert p["blend vs persistence"]["skill"] == pytest.approx(r["models"]["blend"]["skill_vs_persistence"])
    assert p["blend vs persistence"]["skill_ci95"] == pytest.approx(r["models"]["blend"]["skill_ci95"])
    want = 1 - r["models"]["mean3"]["rmse"] / r["models"]["blend"]["rmse"]
    assert p["mean3 vs blend"]["skill"] == pytest.approx(want) and 0 <= p["mean3 vs blend"]["share_of_days_better"] <= 1
