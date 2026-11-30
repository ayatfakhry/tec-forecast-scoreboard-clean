"""Dashboard: values from the results files, nothing hard-coded, static page in sync, browser Klobuchar = Python."""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest
from conftest import ROOT

sys.path.insert(0, os.path.join(ROOT, "dashboard"))
import build_static  # noqa: E402
import data  # noqa: E402

import klobuchar  # noqa: E402

SOURCES = [os.path.join(ROOT, "dashboard", f) for f in ("app.py", "data.py", "build_static.py", "static/app.js", "static/klob.js")]


def raw(name):
    return json.load(open(os.path.join(ROOT, name)))


def test_values_come_from_the_results_files():
    for key, f in data.PERIODS.items():
        r, p = raw(f), data.period(key)
        assert p["days"]["value"] == r["days"]
        for m, v in p["models"].items():
            assert v["rmse"]["value"] == r["models"][m]["rmse"] and v["ci"]["value"] == r["models"][m]["rmse_ci95"]
            assert v["skill_ci"]["value"] == r["models"][m]["skill_ci95"]
            assert v["bands"]["value"] == r["models"][m]["by_band_rmse"]
    k = data.klob_example()
    assert k["alpha"]["value"] == klobuchar.parse_header(open(os.path.join(ROOT, "tests/fixtures/brdc1180_8sats.21n")).read())["GPSA"]


def test_posthoc_values_come_from_the_files():
    ph = data.posthoc()
    for key, f in data.POSTHOC.items():
        if ph[key] is None:
            continue
        r = raw(f)
        for m, v in ph[key]["models"].items():
            assert v["skill_ci"]["value"] == r["models"][m]["skill_ci95"] and v["post_hoc"] == r["models"][m]["post_hoc"]
        for c in ph[key].get("activity", []):
            assert c["rmse"]["value"] == r["by_activity"]["classes"][c["name"]]["rmse"]
    assert data.v2_status()["run"] == os.path.exists(os.path.join(ROOT, "results", "test2026_v2.json"))


def test_no_result_numbers_hard_coded():
    vals = []
    for f in data.PERIODS.values():
        for v in raw(f)["models"].values():
            vals += [v["rmse"], v["mae"], v["bias"], *v["rmse_ci95"], *v["by_band_rmse"].values()]
            vals += [100 * v["skill_vs_persistence"], *(100 * x for x in v["skill_ci95"])]
    for f in data.POSTHOC.values():
        if os.path.exists(os.path.join(ROOT, f)):
            r = raw(f)
            for v in r["models"].values():
                vals += [v["rmse"], *v["rmse_ci95"], 100 * v["skill_vs_persistence"], *(100 * x for x in v["skill_ci95"])]
            for c in r.get("by_activity", {}).get("classes", {}).values():
                vals += [x for x in c["rmse"].values() if x is not None]
    nums = {f"{x:.2f}" for x in vals} | {f"{x:.1f}" for x in vals if abs(x) >= 10}
    nums = {n for n in nums if len(n.replace(".", "").replace("-", "").lstrip("0")) >= 3}
    for p in SOURCES:
        text = open(p).read()
        found = [n for n in nums if re.search(rf"(?<![\d.]){re.escape(n)}(?![\d])", text)]
        assert not found, f"{os.path.basename(p)} contains result numbers {found}"


def test_static_page_in_sync(tmp_path):
    fresh = build_static.build(tmp_path / "d.html").read_text()
    assert fresh == open(os.path.join(ROOT, "docs", "dashboard.html")).read(), "run python dashboard/build_static.py"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_browser_klobuchar_matches_python(tmp_path):
    k = data.klob_example()
    al, be, mpt = k["alpha"]["value"], k["beta"]["value"], k["m_per_tecu"]["value"]
    cases = [(la, lo, s) for la, lo in [(p["lat"], p["lon"]) for p in data.points()] + [(80, -170), (-70, 179)]
             for s in range(0, 86401, 1800)]
    script = tmp_path / "k.js"
    script.write_text(f"const K = require({json.dumps(os.path.join(ROOT, 'dashboard', 'static', 'klob.js'))});\n"
                      f"console.log(JSON.stringify({json.dumps(cases)}.map(c => K.vtec({al}, {be}, c[0], c[1], c[2], {mpt}))));")
    js = json.loads(subprocess.check_output(["node", str(script)]))
    py = [klobuchar.vtec(al, be, la, lo, s) for la, lo, s in cases]
    assert max(abs(a - b) for a, b in zip(js, py)) < 1e-9


def test_streamlit_app_runs():
    t = pytest.importorskip("streamlit.testing.v1")
    at = t.AppTest.from_file(os.path.join(ROOT, "dashboard", "app.py"), default_timeout=180).run()
    assert not at.exception
    r = raw("results/test2025.json")["models"]
    assert at.metric[1].value == f"{r['persistence']['rmse']:.2f} TECU"
    at.radio[0].set_value("dev").run()
    assert not at.exception
    at.selectbox[0].set_value(4).run()
    assert any("night" in c.value for c in at.caption)
    at.radio[2].set_value("dev").run()
    assert not at.exception
