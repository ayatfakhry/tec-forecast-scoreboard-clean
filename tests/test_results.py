"""The README table must say what the results files say."""
import json
import os

from conftest import ROOT

R = json.load(open(os.path.join(ROOT, "results", "test2025.json")))
D = json.load(open(os.path.join(ROOT, "results", "dev2024.json")))
README = open(os.path.join(ROOT, "README.md")).read()
NAMES = {"persistence": "Persistence (yesterday, same epoch)", "climatology": "27-day median",
         "klobuchar": "Klobuchar (broadcast)", "blend": "Blend"}


def test_readme_table_matches_results():
    for m, label in NAMES.items():
        v = R["models"][m]
        lo, hi = v["rmse_ci95"]
        assert f"| {label} | {v['rmse']:.2f} ({lo:.2f} to {hi:.2f}) |" in README, m
    assert f"{round(100 * R['models']['climatology']['skill_vs_persistence'])}%" in README
    assert f"{round(100 * R['models']['klobuchar']['skill_vs_persistence'], -1):.0f}%" in README
    b = R["models"]["blend"]
    assert f"+{round(100 * b['skill_vs_persistence'])}% ({round(100 * b['skill_ci95'][0])} to {round(100 * b['skill_ci95'][1])}%)" in README
    assert f"biased low by {-R['models']['klobuchar']['bias']:.1f} TECU" in README


def test_same_ranking_in_development_and_test():
    rank = lambda r: sorted(r["models"], key=lambda m: r["models"][m]["rmse"])  # noqa: E731
    assert rank(D) == rank(R) == ["blend", "persistence", "climatology", "klobuchar"]


def test_ratio_klobuchar_to_persistence():
    assert round(R["models"]["klobuchar"]["rmse"] / R["models"]["persistence"]["rmse"], 1) == 2.5
    assert "about 2.5 times worse" in README


def _load(name):
    return json.load(open(os.path.join(ROOT, "results", name)))


def test_band_table_matches_results():
    rows = {"persistence": "Persistence", "climatology": "27-day median", "klobuchar": "Klobuchar", "blend": "Blend"}
    for m, label in rows.items():
        b = R["models"][m]["by_band_rmse"]
        cells = " | ".join(f"{b[k]:.2f}" for k in ("low (|lat| <= 15)", "mid (|lat| 30 to 45)", "high (60N)"))
        assert f"| {label} | {cells} |" in README, m
    d = D["models"]
    assert (f"({d['blend']['by_band_rmse']['low (|lat| <= 15)']:.2f} against "
            f"{d['persistence']['by_band_rmse']['low (|lat| <= 15)']:.2f} TECU" in README)


def test_posthoc_activity_table_matches_results():
    c = _load("posthoc_test2025.json")["by_activity"]["classes"]
    for label, key in (("Quiet (< 4)", "quiet (Kp < 4)"), ("Active (4 to < 5)", "active (4 <= Kp < 5)"),
                       ("Storm (>= 5)", "storm (Kp >= 5)")):
        x = c[key]
        cells = " | ".join(f"{x['rmse'][m]:.2f}" for m in ("persistence", "blend", "mean3", "klobuchar"))
        assert f"| {label} | {x['days']} | {cells} |" in README, label


def test_posthoc_text_matches_results():
    t, d = _load("posthoc_test2025.json")["models"], _load("posthoc_dev2024.json")["models"]
    assert f"RMSE {t['recurrence27']['rmse']:.2f}, skill {round(100 * t['recurrence27']['skill_vs_persistence'])}%" in README
    m = t["mean3"]
    assert (f"RMSE {m['rmse']:.2f}, {m['rmse_ci95'][0]:.2f} to {m['rmse_ci95'][1]:.2f}, skill "
            f"+{round(100 * m['skill_vs_persistence'])}% against +{round(100 * t['blend']['skill_vs_persistence'])}%") in README
    assert f"+{round(100 * d['mean3']['skill_vs_persistence'])}% against +{round(100 * d['blend']['skill_vs_persistence'])}%" in README
    assert all(v["post_hoc"] for k, v in t.items() if k in ("recurrence27", "mean3"))


def test_rapid_text_matches_results():
    r = _load("posthoc_rapid_test2025.json")
    p, b = r["models"]["persistence"], r["models"]["blend"]
    assert r["forecast_input"].startswith("separate")
    assert (f"persistence {p['rmse']:.2f} ({p['rmse_ci95'][0]:.2f} to {p['rmse_ci95'][1]:.2f}), "
            f"blend {b['rmse']:.2f} ({b['rmse_ci95'][0]:.2f} to {b['rmse_ci95'][1]:.2f}), "
            f"skill +{round(100 * b['skill_vs_persistence'])}%") in README


def test_frozen_runs_report_no_skipped_days():
    for r in (R, D):
        assert r["skipped_days"] == [] and r["version"] == "0.2.0"
