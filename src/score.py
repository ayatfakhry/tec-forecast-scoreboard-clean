"""Score the 24-hour VTEC forecasts of PROTOCOL.md over a period.

Usage (the v0.1.0 form still works):
  python src/score.py START END LABEL OUT.json
  python src/score.py START END LABEL OUT.json --points results/points.csv.gz   # score from the point table
  python src/score.py ... --exploratory           # also the post-hoc models of models.EXPLORATORY
  python src/score.py ... --kp data/kp.txt         # also scores split by geomagnetic activity (post-hoc)
  python src/score.py ... --extra NAME=PATTERN     # also an external forecast given as IONEX files (post-hoc)
  python src/score.py ... --history-data DIR       # forecasts from other maps (e.g. rapid), truth unchanged (post-hoc)
  python src/score.py ... --pair mean3:blend       # skill of one model against another, same bootstrap

The frozen part (four models, overall RMSE/MAE/bias, bootstrap) is computed exactly as in v0.1.0.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import klobuchar  # noqa: E402
import models  # noqa: E402
from ionex import interp, read_maps  # noqa: E402
from points import BANDS, BANDS_V010, EPOCHS_H, PTS, day_points, ionex_path, load_points, point_name  # noqa: E402

VERSION = "0.3.0"
N_BOOT, BLOCK_DAYS, SEED = 1000, 7, 0
EPOCH_S = [h * 3600.0 for h in EPOCHS_H]


def rmse(a):
    return float(np.sqrt(np.nanmean(a ** 2)))


def skill(e, base):
    rb = rmse(base)
    return 1 - rmse(e) / rb if rb > 0 else float("nan")


def doy_key(d):
    return f"{d.year}{d.timetuple().tm_yday:03d}"


class Source:
    """Point values per day, from the IONEX files or from the point table. None when a day is missing."""

    def __init__(self, data_dir="data", points=None):
        self.data_dir, self.cache = data_dir, {}
        self.table = load_points(points) if points else None

    def __call__(self, d):
        if d not in self.cache:
            if self.table is not None:
                self.cache[d] = self.table.get(d)
            else:
                try:
                    self.cache[d] = day_points(ionex_path(self.data_dir, d))
                except (OSError, ValueError):
                    self.cache[d] = None
        return self.cache[d]


def load_klob(files):
    kl = {}
    for f in files:
        kl.update(json.load(open(f)))
    return kl


def klob_forecast(kl, d):
    k = kl.get(doy_key(d), {})
    if "GPSA" not in k or "GPSB" not in k:
        return None
    return klobuchar.vtec_grid(k["GPSA"], k["GPSB"], PTS, EPOCH_S)


def read_kp(path):
    """Daily maximum Kp from the GFZ file Kp_ap_Ap_SN_F107_since_1932.txt or Kp_ap_since_1932.txt
    (columns: YYYY MM DD hh.h hh._m days days_m Kp ...)."""
    out = {}
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        f = line.split()
        d, kp = dt.date(int(f[0]), int(f[1]), int(f[2])), float(f[7])
        if kp >= 0:
            out[d] = max(out.get(d, -1.0), kp)
    return out


KP_CLASSES = (("quiet (Kp < 4)", 0.0, 4.0), ("active (4 <= Kp < 5)", 4.0, 5.0), ("storm (Kp >= 5)", 5.0, 10.0))


def extra_forecast(pattern, d):
    """Forecast for day d from an external IONEX file: maps whose epochs fall on d at 00, 02, ... 22 UTC.
    PATTERN may use {y}, {yy}, {doy}, {date}; the first matching file is used."""
    p = pattern.format(y=d.year, yy=f"{d.year % 100:02d}", doy=f"{d.timetuple().tm_yday:03d}", date=d.isoformat())
    files = sorted(glob.glob(p))
    if not files:
        return None
    try:
        arr, epochs, lats, lons = read_maps(files[0])
    except (OSError, ValueError):
        return None
    order = np.argsort(-lats)
    arr, lats = arr[:, order], lats[order]
    want = [dt.datetime.combine(d, dt.time()) + dt.timedelta(hours=h) for h in EPOCHS_H]
    idx = [epochs.index(t) if t in epochs else None for t in want]
    if None in idx:
        return None
    return np.stack([interp(arr[idx], lats, lons, la, lo) for la, lo in PTS], axis=-1)


def boot_indices(nd):
    """Block bootstrap over days (v0.1.0 procedure, same seed, same draws)."""
    rng = np.random.default_rng(SEED)
    blocks = [(s, min(s + BLOCK_DAYS, nd)) for s in range(0, nd, BLOCK_DAYS)]
    return [np.concatenate([np.arange(*blocks[i]) for i in rng.integers(0, len(blocks), len(blocks))]) for _ in range(N_BOOT)]


def summarise(e, base, boot, days):
    r = {"rmse": rmse(e), "mae": float(np.nanmean(np.abs(e))), "bias": float(np.nanmean(e))}
    bs = [rmse(e[i]) for i in boot]
    r["rmse_ci95"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
    r["skill_vs_persistence"] = skill(e, base)
    sk = [skill(e[i], base[i]) for i in boot]
    r["skill_ci95"] = [float(np.percentile(sk, 2.5)), float(np.percentile(sk, 97.5))]
    ma = [float(np.nanmean(np.abs(e[i]))) for i in boot]
    r["mae_ci95"] = [float(np.percentile(ma, 2.5)), float(np.percentile(ma, 97.5))]
    r["by_band_rmse"] = {b: rmse(e[:, :, ix]) for b, ix in BANDS.items()}
    r["by_band_rmse_v010_grouping"] = {b: rmse(e[:, :, ix]) for b, ix in BANDS_V010.items()}
    r["by_point_rmse"] = {point_name(i): rmse(e[:, :, i]) for i in range(len(PTS))}
    r["by_epoch_rmse"] = {f"{h:02d} UTC": rmse(e[:, k, :]) for k, h in enumerate(EPOCHS_H)}
    months = sorted({d[:7] for d in days})
    r["by_month_rmse"] = {m: rmse(e[[i for i, d in enumerate(days) if d.startswith(m)]]) for m in months}
    return r


def run(start, end, label, source=None, klob=None, exploratory=False, kp=None, extra=None, history=None, pairs=None):
    """history: optional separate source for the maps the forecasts are made from (for example rapid
    maps, which exist the next day), while `source` stays the truth. Default: the same maps.
    pairs: list of (model, reference) for which the skill of one model against another is reported with
    the same bootstrap (for example ("mean3", "blend"))."""
    source = source or Source()
    history = history or source
    kl = klob if klob is not None else {}
    extra = extra or {}
    d0, d1 = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    names = list(models.FROZEN) + (list(models.EXPLORATORY) if exploratory else []) + list(extra)
    err = {m: [] for m in names}
    days, skipped = [], []
    d = d0
    while d <= d1:
        D = d - dt.timedelta(1)
        hist = [history(D - dt.timedelta(i)) for i in range(models.WINDOW)]
        truth = source(d)
        kf = klob_forecast(kl, d)
        ext = {n: extra_forecast(p, d) for n, p in extra.items()}
        why = ("no truth map" if truth is None else "history incomplete" if any(h is None for h in hist)
               else "no Klobuchar coefficients" if kf is None else
               next((f"no {n} forecast" for n, v in ext.items() if v is None), None))
        if why:
            skipped.append({"date": d.isoformat(), "reason": why})
            d += dt.timedelta(1)
            continue
        hist = np.stack(hist)
        fc = models.frozen_forecasts(hist, kf)
        if exploratory:
            fc.update(models.exploratory_forecasts(hist))
        fc.update(ext)
        for m in names:
            err[m].append(fc[m] - truth)
        days.append(d.isoformat())
        d += dt.timedelta(1)
    if not days:
        raise SystemExit(f"no day could be scored between {start} and {end}: {skipped[:3]}")
    E = {m: np.array(v) for m, v in err.items()}     # (days, 12 epochs, 12 points)
    boot = boot_indices(len(days))
    base = E["persistence"]
    res = {"label": label, "start": start, "end": end, "days": len(days), "version": VERSION,
           "forecast_input": "same maps as truth" if history is source else "separate maps (see command line)",
           "points": [list(p) for p in PTS], "skipped_days": skipped, "models": {}}
    for m in names:
        res["models"][m] = summarise(E[m], base, boot, days)
        res["models"][m]["post_hoc"] = m not in models.FROZEN
    if pairs:
        res["pairwise_skill"] = {}
        for a_, b_ in pairs:
            sk = [skill(E[a_][i], E[b_][i]) for i in boot]
            res["pairwise_skill"][f"{a_} vs {b_}"] = {
                "skill": skill(E[a_], E[b_]), "skill_ci95": [float(np.percentile(sk, 2.5)), float(np.percentile(sk, 97.5))],
                "share_of_days_better": float(np.mean([rmse(E[a_][k]) < rmse(E[b_][k]) for k in range(len(days))]))}
    if kp is not None:
        dmax = np.array([kp.get(dt.date.fromisoformat(x), np.nan) for x in days])
        res["by_activity"] = {"post_hoc": True, "classes": {}}
        for cname, lo, hi in KP_CLASSES:
            ix = np.where((dmax >= lo) & (dmax < hi))[0]
            res["by_activity"]["classes"][cname] = {"days": int(len(ix)), "rmse": {m: rmse(E[m][ix]) if len(ix) else None for m in names}}
        res["by_activity"]["days_without_kp"] = int(np.isnan(dmax).sum())
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("start"), ap.add_argument("end"), ap.add_argument("label"), ap.add_argument("out")
    ap.add_argument("--data", default="data", help="folder with the daily IONEX files")
    ap.add_argument("--points", help="score from a point table written by src/points.py instead of the IONEX files")
    ap.add_argument("--history-data", help="folder of the maps the forecasts are made from, if not the truth maps "
                    "(for example ESA rapid maps; post-hoc)")
    ap.add_argument("--klob", nargs="*", default=None, help="Klobuchar JSON files (default data/klob*.json)")
    ap.add_argument("--exploratory", action="store_true")
    ap.add_argument("--kp", help="GFZ Kp file")
    ap.add_argument("--extra", action="append", default=[], metavar="NAME=PATTERN")
    ap.add_argument("--pair", action="append", default=[], metavar="MODEL:REFERENCE",
                    help="also report the skill of MODEL against REFERENCE, e.g. mean3:blend")
    a = ap.parse_args(argv)
    kfiles = a.klob if a.klob is not None else sorted(glob.glob(os.path.join(a.data, "klob*.json")))
    extra = dict(x.split("=", 1) for x in a.extra)
    r = run(a.start, a.end, a.label, Source(a.data, a.points), load_klob(kfiles), a.exploratory,
            read_kp(a.kp) if a.kp else None, extra, Source(a.history_data) if a.history_data else None,
            [tuple(x.split(":", 1)) for x in a.pair])
    with open(a.out, "w") as fh:
        json.dump(r, fh, indent=1)
    for m, v in r["models"].items():
        tag = "  (post-hoc)" if v["post_hoc"] else ""
        print(f"{m:13s} RMSE {v['rmse']:.2f} {v['rmse_ci95'][0]:.2f}-{v['rmse_ci95'][1]:.2f}  "
              f"skill {v['skill_vs_persistence']:+.2f}  bias {v['bias']:+.2f}{tag}")
    for k, v in r.get("pairwise_skill", {}).items():
        print(f"{k:24s} skill {v['skill']:+.3f} ({v['skill_ci95'][0]:+.3f} to {v['skill_ci95'][1]:+.3f}), "
              f"better on {100 * v['share_of_days_better']:.0f}% of days")
    if r["skipped_days"]:
        print(f"{len(r['skipped_days'])} days skipped, first: {r['skipped_days'][0]}")


if __name__ == "__main__":
    main()
