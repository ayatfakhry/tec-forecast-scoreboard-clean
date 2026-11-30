# TEC forecast scoreboard

A preregistered test of 24-hour forecasts of vertical total electron content (VTEC), scored the same way every time.

**Result in one line:** yesterday's value is hard to beat. A 27-day-median-times-recent-ratio blend improves on it by about 7% (95% interval 3 to 10%) on a period it was never tuned on, and by about 9% in a second preregistered test (see below); the broadcast Klobuchar model is about 2.5 times worse than yesterday's value.

![RMSE per model](figures/rmse.png)

Version 0.3.0. Dashboard: open `docs/dashboard.html` in a browser, or run `streamlit run dashboard/app.py` (see `dashboard/README.md`). Every number on it is read from `results/`.

## Frozen test, 1 Jan to 31 Oct 2025 (RMSE in TECU, 95% interval)

| Model | RMSE | Skill vs yesterday |
|---|---|---|
| Persistence (yesterday, same epoch) | 5.75 (5.34 to 6.16) | 0 |
| 27-day median | 6.86 (6.13 to 7.58) | -19% |
| Klobuchar (broadcast) | 14.37 (13.35 to 15.35) | -150% (biased low by 8.1 TECU) |
| Blend | 5.35 (4.96 to 5.71) | +7% (3 to 10%) |

Development period Feb to Dec 2024 gave the same ranking (`results/dev2024.json`). The protocol (`PROTOCOL.md`) and the scoring code were written before the 2025 run was started, but this repository cannot show that, and its git history is not evidence of the order of anything (see Provenance). The order rests on the author's word.

RMSE by latitude band (frozen test, TECU; bands by absolute latitude: low |lat| <= 15, mid 30 to 45, high 60N; this is the corrected grouping, see "Changes in v0.2.0"):

| Model | Low | Mid | High (60N) |
|---|---|---|---|
| Persistence | 6.26 | 5.63 | 4.18 |
| 27-day median | 7.86 | 6.51 | 4.55 |
| Klobuchar | 20.55 | 10.30 | 6.79 |
| Blend | 6.02 | 5.09 | 4.13 |

The overall numbers above did not change with the grouping. In the development period the blend did not beat persistence at low latitudes (6.64 against 6.63 TECU; `results/dev2024.json`); its gain there comes from the mid and high latitudes.

## Method
- Truth: ESA/ESOC final global ionosphere maps, 2-hourly, open data, no account.
- 12 fixed grid points from the equator to 60N, plus southern and other longitudes.
- Forecast issued at 00 UTC for the next day's 12 epochs, from maps up to the end of the previous day.
- Intervals: bootstrap over 7-day blocks of days.

## Limits (read these)
- The truth is another model's map, not raw measurements, so errors include the map's own error.
- Persistence, climatology and the blend are built from the same maps as the truth, so any error the maps repeat from day to day cancels in their score. The Klobuchar model gets no such help. Part of its gap is this, and part is that the maps include the plasmasphere, which the Klobuchar model was never meant to cover.
- The forecasts use final maps, which are published days to weeks later. A forecaster at 00 UTC would have rapid maps, which are noisier. Post-hoc, forecasts made from ESA rapid maps (history from 1 Dec 2024) and scored against the same final maps gave almost the same result: persistence 5.81 (5.40 to 6.22), blend 5.39 (5.00 to 5.75), skill +7% (`results/posthoc_rapid_test2025.json`).
- 12 points, one 10-month test period, a moderate-to-high solar activity phase.
- Only the Klobuchar model uses the broadcast message; no physics-based model is included.
- The blend's settings (27 days, clip 0.5 to 2) were chosen before testing, not tuned.

## Changes in v0.2.0 (after the frozen test)

Nothing in the frozen scoring changed. `tests/test_score.py` keeps a copy of the v0.1.0 scoring loop and checks that every frozen number (RMSE, MAE, bias, intervals, skill) comes out bit for bit the same.

Fixed:
- **Latitude bands.** The "low (|lat|<=15)" band contained the 30S point. Bands are now built from the point list by absolute latitude, so 30S is in the 30 to 45 band. The old grouping is still written as `by_band_rmse_v010_grouping`. The stored results files were regenerated with v0.2.0; every frozen number (RMSE, intervals, skill, bias) is identical to the v0.1.0 run, only the band numbers and the new fields changed.
- **Missing or broken files.** v0.1.0 stopped with an error on a missing map. Now such days are skipped and listed in `skipped_days`. The IONEX reader also checks the epoch of every map, so a file with a missing or shifted map is refused instead of being read one epoch off.
- `fetch.py` failed if `data/` did not exist and could leave a partial file; `klob_fetch.py` ran its download on import and split the coefficients on spaces. All three are fixed.
- The figure had no script; `src/plot.py` draws it from the results files.
- The two tests needed a downloaded file and were skipped in CI, so CI tested nothing. The tests now use real fixtures (IGS maps of 4 and 5 December 2010, a GPS navigation header of 28 April 2021) and synthetic data, and they run in CI.

Added, all post-hoc and reported separately (`post_hoc: true` in the results):
- `--exploratory`: two more simple baselines, the value 27 days before (one solar rotation) and the mean of the last three days.
- `--kp`: scores split by geomagnetic activity of the target day (daily maximum Kp: below 4, 4 to 5, 5 and above), with the GFZ Kp file (`src/kp_fetch.py`).
- `--history-data`: forecasts made from another set of maps (for example rapid maps) while the truth stays the final maps.
- `--extra NAME=PATTERN`: any external forecast given as IONEX files, such as the predicted maps some analysis centres publish, scored on the same points and days.
- More detail per model: MAE interval, RMSE per point, per UTC epoch and per month.
- `src/points.py` writes a small table of the maps at the 12 points (`results/points_2024_2025.csv.gz` after a run), so anyone can rescore without downloading the maps: `score.py ... --points results/points_2024_2025.csv.gz`.

Post-hoc results on the 2025 test period (`results/posthoc_test2025.json`), RMSE in TECU:

| Geomagnetic activity (daily max Kp) | Days | Persistence | Blend | Mean of last 3 days | Klobuchar |
|---|---|---|---|---|---|
| Quiet (< 4) | 171 | 4.90 | 4.72 | 4.57 | 13.86 |
| Active (4 to < 5) | 82 | 6.22 | 5.50 | 5.43 | 14.57 |
| Storm (>= 5) | 51 | 7.36 | 6.87 | 6.78 | 15.65 |

The value 27 days before is much worse than yesterday's value (RMSE 9.93, skill -73%). The mean of the last three days has a higher skill against persistence than the blend (RMSE 5.23, 4.87 to 5.59, skill +9% against +7%), and it did in 2024 too (+10% against +7%, `results/posthoc_dev2024.json`). Both baselines were added after the test, and the two were not compared with each other under the bootstrap, so this is a hypothesis, not a finding. `PROTOCOL_v2.md` tests it on a new year (see below). The IONEX reader and the Klobuchar code agree with RTKLIB (map values identical, Klobuchar within 0.54%; `scripts/rtklib_check/run.sh`).

## A preregistered test of the post-hoc winner

`PROTOCOL_v2.md` fixes, before any of it is scored, a test on 1 November 2025 to 31 October 2026 with the same truth, points and bootstrap. Three hypotheses are decided in advance: the three-day mean beats persistence (H1), the blend still beats persistence (H2), and the three-day mean beats the blend (H3, using the skill of one against the other with its own 95% interval). `scripts/run_v2.sh` runs it once. It refuses to run unless `PROTOCOL_v2.md` and `src/` are committed and unchanged, and it records the commit it ran from. Status: run once, result below.

### Result of the v2 test (1 Nov 2025 to 31 Oct 2026)

The test ran once, on 30 November 2026, after `PROTOCOL_v2.md` was committed and pushed in the original repository. `results/test2026_v2_run.json` records the commit it ran from; that commit is in the original repository, not in this one (see Provenance). 364 days were scored and 1 was skipped (10 July 2026, no Klobuchar coefficients). Skill is the relative reduction of RMSE against persistence, with a 95% interval from the bootstrap in the protocol.

| Hypothesis | Verdict | Skill | 95% interval |
|---|---|---|---|
| H1: three-day mean beats persistence | confirmed | +0.076 | +0.051 to +0.100 |
| H2: blend beats persistence | confirmed | +0.094 | +0.063 to +0.121 |
| H3: three-day mean beats the blend | not confirmed | -0.020 | -0.052 to +0.010 |

H3 is not confirmed: the interval contains zero, and the three-day mean was better than the blend on 47.8% of days. The blend and the three-day mean are not distinguishable on this test.

RMSE in TECU (95% interval):

| Model | RMSE | 95% interval | Skill vs persistence |
|---|---|---|---|
| persistence | 4.77 | 4.39 to 5.18 | 0 |
| blend | 4.32 | 4.04 to 4.65 | +0.094 |
| three-day mean | 4.41 | 4.09 to 4.76 | +0.076 |
| climatology | 5.49 | 5.10 to 5.89 | -0.151 |
| 27-day recurrence | 7.05 | 6.57 to 7.56 | -0.476 |
| Klobuchar | 10.72 | 10.00 to 11.42 | -1.246 |

Scores by geomagnetic activity are post-hoc: the classes were not part of the protocol. RMSE in TECU:

| Class (Kp) | Days | persistence | blend | three-day mean | climatology |
|---|---|---|---|---|---|
| quiet (Kp < 4) | 243 | 4.03 | 3.73 | 3.85 | 5.19 |
| active (4 <= Kp < 5) | 68 | 5.10 | 4.65 | 4.71 | 5.52 |
| storm (Kp >= 5) | 53 | 6.99 | 6.06 | 6.09 | 6.69 |

The blend and the three-day mean are better than persistence in all three classes. On storm days climatology is better than persistence. The rapid-map variant of this test was not run.

## Provenance

This repository is a repackaged copy of the project. The original repository had a messy history from the way its files were uploaded, so the same files were committed again here in a few groups, on the dates shown in the commit list. The commits and dates in this repository show when the files were repackaged. They are not the original history and are not evidence of the order in which the protocols, the code and the results were produced. In particular, `PROTOCOL_v2.md` was committed and pushed in the original repository before the v2 test was run there (`results/test2026_v2_run.json` gives the protocol's first commit time, 2026-11-30T21:03:48Z, and the run time, 2026-11-30T21:08:21Z); this repository cannot show that, and the original repository is private. The test was run once and was not rerun for the copy. The files of the results are copied from the original repository unchanged.

## Run it
```
pip install -r requirements.txt
scripts/reproduce.sh          # downloads, scores 2024 and 2025, writes the point table and the figure, runs the tests
scripts/reproduce.sh extra    # also the post-hoc analyses
scripts/check_preregistration.sh   # protocol and scorer committed before the frozen result? (git clone only)
scripts/rtklib_check/run.sh        # compare the IONEX reader and Klobuchar model with RTKLIB (needs a C compiler)
scripts/run_v2.sh                  # the preregistered v2 test, once, after PROTOCOL_v2.md is committed and pushed
```
Or step by step:
```
python src/fetch.py 2024-01-01 2024-12-31
python src/fetch.py 2025-01-01 2025-10-31
python src/klob_fetch.py 2024-01-01 2024-12-31 data/klob2024.json
python src/klob_fetch.py 2025-01-01 2025-10-31 data/klob2025.json
python src/score.py 2025-01-01 2025-10-31 frozen_test results/test2025.json
pytest
```
MIT license.
