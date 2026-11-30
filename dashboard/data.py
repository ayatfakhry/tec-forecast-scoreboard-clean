"""Data layer shared by the Streamlit app and the static page. Every number comes from results/ (or the
fixtures and code for the Klobuchar demo) and carries its source; nothing is typed in."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import klobuchar  # noqa: E402
import models  # noqa: E402
from points import PTS, point_name  # noqa: E402
from score import VERSION  # noqa: E402

PERIODS = {"test": "results/test2025.json", "dev": "results/dev2024.json"}
LABELS = {"persistence": "Persistence", "climatology": "27-day median", "klobuchar": "Klobuchar", "blend": "Blend"}


def sourced(value, file, path):
    return {"value": value, "source": file, "path": path}


def load(name):
    return json.loads((ROOT / name).read_text())


def version():
    return VERSION


def period(key):
    f = PERIODS[key]
    r = load(f)
    ms = {}
    for m in models.FROZEN:
        v = r["models"][m]
        ms[m] = dict(label=LABELS[m],
                     rmse=sourced(v["rmse"], f, f"models.{m}.rmse"),
                     ci=sourced(v["rmse_ci95"], f, f"models.{m}.rmse_ci95"),
                     mae=sourced(v["mae"], f, f"models.{m}.mae"),
                     bias=sourced(v["bias"], f, f"models.{m}.bias"),
                     skill=sourced(v["skill_vs_persistence"], f, f"models.{m}.skill_vs_persistence"),
                     skill_ci=sourced(v["skill_ci95"], f, f"models.{m}.skill_ci95"),
                     bands=sourced(v["by_band_rmse"], f, f"models.{m}.by_band_rmse"))
    grouping = "v0.2.0" if "by_band_rmse_v010_grouping" in r["models"]["persistence"] else "v0.1.0"
    return dict(label=r["label"], start=r["start"], end=r["end"], days=sourced(r["days"], f, "days"),
                version=sourced(r.get("version", "0.1.0"), f, "version (absent = 0.1.0)"),
                band_grouping=grouping, models=ms)


def points():
    return [dict(name=point_name(i), lat=la, lon=lo) for i, (la, lo) in enumerate(PTS)]


def klob_example():
    """Klobuchar coefficients from the real navigation header in tests/fixtures (28 April 2021)."""
    f = "tests/fixtures/brdc1180_8sats.21n"
    k = klobuchar.parse_header((ROOT / f).read_text())
    return dict(alpha=sourced(k["GPSA"], f, "ION ALPHA"), beta=sourced(k["GPSB"], f, "ION BETA"),
                m_per_tecu=sourced(klobuchar.M_PER_TECU, "src/klobuchar.py", "M_PER_TECU"))


def readme_section(title):
    text = (ROOT / "README.md").read_text()
    block = text.split(f"## {title}", 1)[1].split("\n## ", 1)[0]
    return [re.sub(r"\s+", " ", l[2:]).strip() for l in block.splitlines() if l.startswith("- ")]


def notes():
    return [
        "The stored results were regenerated with v0.2.0. Every frozen number is identical to the v0.1.0 run; "
        "only the band numbers (now by absolute latitude) and the extra fields changed.",
        "Activity classes, the two extra baselines and the rapid-map run are post-hoc: they were added after "
        "the 2025 test had been scored.",
        "The Klobuchar demo uses the coefficients broadcast on 28 April 2021, from the fixture file. It shows "
        "the shape of the model, not the scored period.",
    ]


POSTHOC = {"test": "results/posthoc_test2025.json", "dev": "results/posthoc_dev2024.json",
           "rapid": "results/posthoc_rapid_test2025.json"}
LABELS_ALL = {**LABELS, "mean3": "Mean of last 3 days", "recurrence27": "27 days before"}


def _models(f, r, names):
    out = {}
    for m in names:
        if m in r["models"]:
            v = r["models"][m]
            out[m] = dict(label=LABELS_ALL[m], post_hoc=v.get("post_hoc", False),
                          rmse=sourced(v["rmse"], f, f"models.{m}.rmse"), ci=sourced(v["rmse_ci95"], f, f"models.{m}.rmse_ci95"),
                          skill=sourced(v["skill_vs_persistence"], f, f"models.{m}.skill_vs_persistence"),
                          skill_ci=sourced(v["skill_ci95"], f, f"models.{m}.skill_ci95"))
    return out


def posthoc():
    """Post-hoc results, when the files exist (None otherwise)."""
    out = {}
    for key, f in POSTHOC.items():
        if not (ROOT / f).exists():
            out[key] = None
            continue
        r = load(f)
        names = list(LABELS_ALL)
        d = dict(start=r["start"], end=r["end"], days=sourced(r["days"], f, "days"), models=_models(f, r, names),
                 forecast_input=sourced(r.get("forecast_input", "same maps as truth"), f, "forecast_input"))
        if "by_activity" in r:
            d["activity"] = [dict(name=c, days=sourced(x["days"], f, f"by_activity.classes['{c}'].days"),
                                  rmse=sourced({m: v for m, v in x["rmse"].items()}, f, f"by_activity.classes['{c}'].rmse"))
                             for c, x in r["by_activity"]["classes"].items()]
        out[key] = d
    return out


def v2_status():
    f = "results/test2026_v2.json"
    if not (ROOT / f).exists():
        return dict(run=False, protocol="PROTOCOL_v2.md")
    from v2 import hypotheses
    return dict(run=True, protocol="PROTOCOL_v2.md",
                hypotheses=sourced(hypotheses(load(f)), f, "models / pairwise_skill (src/v2.py)"))
