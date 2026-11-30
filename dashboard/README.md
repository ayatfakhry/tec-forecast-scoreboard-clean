# Dashboard

Two views of the same results. Both read every number from `results/` through `dashboard/data.py`;
`tests/test_dashboard.py` checks that nothing is typed in.

| | Static page | Streamlit |
| --- | --- | --- |
| Open | `docs/dashboard.html` in any browser, offline | `pip install -r requirements-dashboard.txt` then `streamlit run dashboard/app.py` |
| Klobuchar curve | JavaScript port (`static/klob.js`), checked against Python in Node | `src/klobuchar.py` itself |

Tabs: the scoreboard (RMSE with 95% intervals, both periods), skill against persistence in both periods, RMSE by
latitude band (with a warning if a stored file uses the v0.1.0 grouping), the post-hoc results (activity
classes, extra baselines, rapid-map forecasts) and the status of the preregistered v2 test, the broadcast Klobuchar model over a
day at each point, and the limits.

After `results/` changes, rebuild the static page with `python dashboard/build_static.py`; the test
`test_static_page_in_sync` fails if you forget.
