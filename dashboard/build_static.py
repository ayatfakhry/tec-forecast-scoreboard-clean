"""Build docs/dashboard.html: one self-contained page (works offline) from results/ (through
dashboard/data.py), with the Klobuchar demo in dashboard/static/klob.js (checked against Python).

Usage: python dashboard/build_static.py [output.html]
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data  # noqa: E402

STATIC = HERE / "static"


def payload():
    return dict(version=data.version(), periods={k: data.period(k) for k in data.PERIODS}, points=data.points(),
                klob=data.klob_example(), limits=data.readme_section("Limits (read these)"), notes=data.notes(),
                posthoc=data.posthoc(), v2=data.v2_status())


def script_safe(text):
    return text.replace("</", "<\\/")


TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TEC forecast scoreboard</title><style>__CSS__</style></head><body>
<header><div class="wrap">
<h1>TEC forecast scoreboard</h1>
<p>24-hour forecasts of vertical TEC at 12 fixed points, scored against ESA final ionosphere maps under a protocol
written before the test. Version __VERSION__. Every number on this page is read from <code style="color:#12304f">results/</code>.</p>
<nav class="tabs" role="tablist">
<button data-tab="t1" aria-selected="true">Scoreboard</button>
<button data-tab="t2" aria-selected="false">Skill</button>
<button data-tab="t3" aria-selected="false">By latitude</button>
<button data-tab="t6" aria-selected="false">Post-hoc</button>
<button data-tab="t4" aria-selected="false">Klobuchar model</button>
<button data-tab="t5" aria-selected="false">Limits</button>
</nav></div></header>
<main class="wrap">

<section class="panel active" id="t1">
<h2>Is anything better than yesterday's value?</h2>
<div class="kpis" id="kpis"></div><div id="kpi-src"></div>
<div class="card"><div class="row"><span>Period</span>
<div class="seg" role="radiogroup" id="period"><button data-p="test" role="radio" aria-checked="true">Frozen test 2025</button><button data-p="dev" role="radio" aria-checked="false">Development 2024</button></div>
</div><p class="src" id="period-note"></p></div>
<div class="card" id="rmse-chart"></div>
<div class="tw" id="rmse-table"></div>
</section>

<section class="panel" id="t2">
<h2>Skill against persistence, both periods</h2>
<p>Each line is a 95% bootstrap interval over 7-day blocks of days. The blend is the only model whose interval stays
right of zero, and it does so in both periods.</p>
<div class="card" id="forest"></div>
</section>

<section class="panel" id="t3">
<h2>RMSE by latitude band</h2>
<div class="banner" id="band-note"></div>
<div class="card" id="band-chart"></div>
<div class="tw" id="band-table"></div>
</section>

<section class="panel" id="t6">
<h2>Post-hoc: added after the 2025 test</h2>
<div class="banner">Everything on this tab was added after the 2025 test had been scored. It suggests what to test
next; it does not change the preregistered result.</div>
<h3>RMSE by geomagnetic activity of the target day</h3>
<div class="card"><div class="row"><span>Period</span>
<div class="seg" role="radiogroup" id="act-period"><button data-p="test" role="radio" aria-checked="true">2025</button><button data-p="dev" role="radio" aria-checked="false">2024</button></div>
</div></div>
<div class="card" id="act-chart"></div><div class="tw" id="act-table"></div>
<h3>All models, skill against persistence</h3>
<div class="tw" id="ph-table"></div>
<h3>Next: the preregistered v2 test</h3>
<div class="card" id="v2-box"></div>
</section>

<section class="panel" id="t4">
<h2>What the broadcast Klobuchar model predicts over a day</h2>
<p>The GPS broadcast ionosphere model, converted to vertical TEC, with the coefficients broadcast on 28 April 2021.
Pick a point to see its daily curve.</p>
<div class="card"><div class="row"><label>Point<select id="kl-point"></select></label></div><div id="kl-src"></div></div>
<div class="card" id="kl-chart"></div><p id="kl-out"></p>
</section>

<section class="panel" id="t5">
<h2>Limits</h2>
<h3>README, as written</h3><ul class="limits" id="lim-readme"></ul>
<h3>About this dashboard</h3><ul class="limits" id="lim-notes"></ul>
</section>
</main>
<footer><div class="wrap">TEC forecast scoreboard v__VERSION__. MIT licence. Built by <code>dashboard/build_static.py</code>.</div></footer>
<script>__KLOB__</script>
<script>window.DATA = __DATA__;</script>
<script>__APP__</script>
</body></html>
"""


def build(out=None):
    out = pathlib.Path(out) if out else data.ROOT / "docs" / "dashboard.html"
    html = TEMPLATE
    for k, v in (("__CSS__", (STATIC / "style.css").read_text()), ("__KLOB__", script_safe((STATIC / "klob.js").read_text())),
                 ("__APP__", script_safe((STATIC / "app.js").read_text())), ("__VERSION__", data.version()),
                 ("__DATA__", script_safe(json.dumps(payload(), separators=(",", ":"), allow_nan=False)))):
        html = html.replace(k, v)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    return out


if __name__ == "__main__":
    p = build(sys.argv[1] if len(sys.argv) > 1 else None)
    print(f"wrote {p} ({p.stat().st_size / 1024:.0f} KiB)")
