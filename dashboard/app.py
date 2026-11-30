"""TEC forecast scoreboard dashboard (Streamlit).

Run from the repository root:  streamlit run dashboard/app.py
Numbers come from results/ through dashboard/data.py; the Klobuchar curve is computed live with src/klobuchar.py.
"""
import pathlib
import sys

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data  # noqa: E402
import klobuchar  # noqa: E402

COL = {"Persistence": "#257de0", "27-day median": "#00b894", "Klobuchar": "#f47230", "Blend": "#6a4ce2"}
ORDER = ["persistence", "climatology", "klobuchar", "blend"]
st.set_page_config(page_title="TEC forecast scoreboard", layout="wide")


def src(*items):
    seen = []
    for it in items:
        lab = f"`{it['source']}` → `{it['path']}`"
        if lab not in seen:
            seen.append(lab)
    st.caption("Source: " + "; ".join(seen))


P = {k: data.period(k) for k in data.PERIODS}
st.title("TEC forecast scoreboard")
st.markdown(f"24-hour forecasts of vertical TEC at 12 fixed points, scored against ESA final ionosphere maps under a "
            f"protocol written before the test. Version {data.version()}. Every number here is read from `results/`.")
t1, t2, t3, t6, t4, t5 = st.tabs(["Scoreboard", "Skill", "By latitude", "Post-hoc", "Klobuchar model", "Limits"])

with t1:
    T = P["test"]
    b, k, p = T["models"]["blend"], T["models"]["klobuchar"], T["models"]["persistence"]
    c = st.columns(4)
    c[0].metric("Blend skill vs yesterday", f"{100 * b['skill']['value']:+.0f}%",
                help=f"95%: {100 * b['skill_ci']['value'][0]:+.0f}% to {100 * b['skill_ci']['value'][1]:+.0f}%")
    c[1].metric("Persistence RMSE (reference)", f"{p['rmse']['value']:.2f} TECU")
    c[2].metric("Klobuchar RMSE / persistence", f"{k['rmse']['value'] / p['rmse']['value']:.1f}x")
    c[3].metric("Days in the frozen test", T["days"]["value"])
    src(b["skill"], b["skill_ci"], p["rmse"], k["rmse"], T["days"])
    key = st.radio("Period", ["test", "dev"], horizontal=True,
                   format_func={"test": "Frozen test 2025", "dev": "Development 2024"}.get)
    Q = P[key]
    rows = pd.DataFrame([dict(model=Q["models"][m]["label"], rmse=Q["models"][m]["rmse"]["value"],
                              lo=Q["models"][m]["ci"]["value"][0], hi=Q["models"][m]["ci"]["value"][1],
                              mae=Q["models"][m]["mae"]["value"], bias=Q["models"][m]["bias"]["value"],
                              skill=Q["models"][m]["skill"]["value"]) for m in ORDER])
    x = alt.X("model:N", sort=list(COL), title=None)
    bars = alt.Chart(rows).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=x, y=alt.Y("rmse:Q", title="RMSE (TECU)"),
        color=alt.Color("model:N", scale=alt.Scale(domain=list(COL), range=list(COL.values())), legend=None),
        tooltip=["model", alt.Tooltip("rmse:Q", format=".2f"), alt.Tooltip("lo:Q", format=".2f"), alt.Tooltip("hi:Q", format=".2f")])
    err = alt.Chart(rows).mark_errorbar(ticks=True).encode(x=x, y="lo:Q", y2="hi:Q")
    st.altair_chart((bars + err).properties(height=320), width="stretch")
    st.caption(f"{Q['start']} to {Q['end']}, {Q['days']['value']} days. Stored by version {Q['version']['value']}.")
    src(Q["models"]["blend"]["rmse"], Q["models"]["blend"]["ci"])
    st.dataframe(rows.round(3), hide_index=True, width="stretch")

with t2:
    st.subheader("Skill against persistence, both periods")
    rows = []
    for key, name in (("dev", "development 2024"), ("test", "frozen test 2025")):
        for m in ("climatology", "klobuchar", "blend"):
            r = P[key]["models"][m]
            rows.append(dict(model=r["label"], period=name, skill=r["skill"]["value"],
                             lo=r["skill_ci"]["value"][0], hi=r["skill_ci"]["value"][1]))
    df = pd.DataFrame(rows)
    y = alt.Y("model:N", sort=["27-day median", "Klobuchar", "Blend"], title=None)
    yo = alt.YOffset("period:N")
    rule = alt.Chart(df).mark_rule(strokeWidth=2).encode(x=alt.X("lo:Q", axis=alt.Axis(format="%"), title="skill vs persistence"),
                                                         x2="hi:Q", y=y, yOffset=yo, color=alt.Color("period:N", scale=alt.Scale(range=["#7a8696", "#1b2430"])))
    pts = alt.Chart(df).mark_point(filled=True, size=70).encode(
        x="skill:Q", y=y, yOffset=yo, color="period:N", shape="period:N",
        tooltip=["model", "period", alt.Tooltip("skill:Q", format=".1%"), alt.Tooltip("lo:Q", format=".1%"), alt.Tooltip("hi:Q", format=".1%")])
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="#9aa6b5").encode(x="x:Q")
    st.altair_chart((rule + pts + zero).properties(height=260), width="stretch")
    src(P["test"]["models"]["blend"]["skill_ci"], P["dev"]["models"]["blend"]["skill_ci"])

with t3:
    key = st.radio("Period ", ["test", "dev"], horizontal=True,
                   format_func={"test": "Frozen test 2025", "dev": "Development 2024"}.get)
    Q = P[key]
    if Q["band_grouping"] == "v0.1.0":
        st.warning("Grouping of the stored file (v0.1.0): the low band includes the 30S point by mistake. "
                   "Run `scripts/reproduce.sh` to get the corrected bands.")
    rows = pd.DataFrame([dict(model=Q["models"][m]["label"], band=bd, rmse=v)
                         for m in ORDER for bd, v in Q["models"][m]["bands"]["value"].items()])
    ch = alt.Chart(rows).mark_bar().encode(
        x=alt.X("band:N", title=None), xOffset=alt.XOffset("model:N", sort=list(COL)), y=alt.Y("rmse:Q", title="RMSE (TECU)"),
        color=alt.Color("model:N", scale=alt.Scale(domain=list(COL), range=list(COL.values()))),
        tooltip=["model", "band", alt.Tooltip("rmse:Q", format=".2f")])
    st.altair_chart(ch.properties(height=320), width="stretch")
    src(Q["models"]["blend"]["bands"])
    st.dataframe(rows.pivot(index="model", columns="band", values="rmse").round(2), width="stretch")

with t6:
    st.subheader("Post-hoc: added after the 2025 test")
    st.warning("Everything on this tab was added after the 2025 test had been scored. It suggests what to test next; "
               "it does not change the preregistered result.")
    PH = data.posthoc()
    if PH["test"] is None:
        st.info("Run `scripts/reproduce.sh extra` to create the post-hoc results.")
    else:
        key = st.radio("Period  ", ["test", "dev"], horizontal=True, format_func={"test": "2025", "dev": "2024"}.get)
        Q = PH[key]
        show = ["persistence", "blend", "mean3", "klobuchar"]
        rows = pd.DataFrame([dict(activity=f"{c['name']} ({c['days']['value']} days)", model=Q["models"][m]["label"], rmse=c["rmse"]["value"][m])
                             for c in Q["activity"] for m in show])
        cols = {"Persistence": "#257de0", "Blend": "#6a4ce2", "Mean of last 3 days": "#1b2430", "Klobuchar": "#f47230"}
        ch = alt.Chart(rows).mark_bar().encode(
            x=alt.X("activity:N", title=None, sort=None), xOffset=alt.XOffset("model:N", sort=list(cols)),
            y=alt.Y("rmse:Q", title="RMSE (TECU)"), color=alt.Color("model:N", scale=alt.Scale(domain=list(cols), range=list(cols.values()))),
            tooltip=["activity", "model", alt.Tooltip("rmse:Q", format=".2f")])
        st.altair_chart(ch.properties(height=300), width="stretch")
        src(Q["activity"][0]["rmse"])
        tab = []
        for m in ["climatology", "klobuchar", "blend", "recurrence27", "mean3"]:
            row = {"model": PH["test"]["models"][m]["label"] + (" (post-hoc)" if PH["test"]["models"][m]["post_hoc"] else "")}
            for k, name in (("dev", "2024, final maps"), ("test", "2025, final maps"), ("rapid", "2025, from rapid maps")):
                x = PH[k]["models"].get(m) if PH[k] else None
                row[name] = (f"{100 * x['skill']['value']:+.0f}% ({100 * x['skill_ci']['value'][0]:+.0f}% to "
                             f"{100 * x['skill_ci']['value'][1]:+.0f}%)") if x else "not run"
            tab.append(row)
        st.markdown("**All models, skill against persistence**")
        st.dataframe(pd.DataFrame(tab), hide_index=True, width="stretch")
        src(PH["test"]["models"]["mean3"]["skill_ci"])
    st.markdown("**Next: the preregistered v2 test**")
    V = data.v2_status()
    if V["run"]:
        st.dataframe(pd.DataFrame([dict(hypothesis=h, verdict=x["verdict"], skill=x["skill"], lo=x["skill_ci95"][0], hi=x["skill_ci95"][1])
                                   for h, x in V["hypotheses"]["value"].items()]), hide_index=True, width="stretch")
        src(V["hypotheses"])
    else:
        st.info("Not run yet. `PROTOCOL_v2.md` fixes the test on 1 November 2025 to 31 October 2026 before it is scored: "
                "does the three-day mean beat persistence (H1), does the blend still beat persistence (H2), and does "
                "the three-day mean beat the blend (H3)? `scripts/run_v2.sh` runs it once from a committed protocol.")

with t4:
    st.subheader("What the broadcast Klobuchar model predicts over a day")
    E = data.klob_example()
    pts = data.points()
    i = st.selectbox("Point", range(len(pts)), index=2, format_func=lambda j: pts[j]["name"])
    pt = pts[i]
    df = pd.DataFrame({"hour": [s / 3600 for s in range(0, 86401, 900)]})
    df["vtec"] = [klobuchar.vtec(E["alpha"]["value"], E["beta"]["value"], pt["lat"], pt["lon"], h * 3600) for h in df.hour]
    line = alt.Chart(df).mark_line(color="#f47230", strokeWidth=2.2).encode(
        x=alt.X("hour:Q", title="UTC (h)", scale=alt.Scale(domain=[0, 24])), y=alt.Y("vtec:Q", title="vertical TEC (TECU)"),
        tooltip=[alt.Tooltip("hour:Q", format=".2f"), alt.Tooltip("vtec:Q", format=".2f")])
    st.altair_chart(line.properties(height=300), width="stretch")
    st.caption(f"{pt['name']}: {df.vtec.min():.1f} TECU at night (the model's constant 5 ns term) up to {df.vtec.max():.1f} TECU.")
    src(E["alpha"], E["beta"], E["m_per_tecu"])

with t5:
    st.subheader("Limits (README, as written)")
    for s in data.readme_section("Limits (read these)"):
        st.markdown(f"- {s}")
    st.subheader("About this dashboard")
    for s in data.notes():
        st.markdown(f"- {s}")
