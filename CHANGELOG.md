# Changelog

## 0.3.0

Update after the v2 test: the result is in the README (H1 and H2 confirmed, H3 not confirmed) and in `results/`.

Results release of the v0.2.0 tools, plus the preregistration of a second test.

### Results (run locally with v0.2.0)
- 2024 and 2025 rescored: every frozen number identical to v0.1.0; bands corrected (30S in the mid band).
- Post-hoc: scores by geomagnetic activity, two more baselines, forecasts from ESA rapid maps
  (`results/posthoc_*.json`). The three-day mean has the highest skill against persistence in both periods.

### Added
- `PROTOCOL_v2.md`: preregistered test of the three-day mean, the blend and persistence on
  2025-11-01 to 2026-10-31, with three hypotheses decided in advance.
- `scripts/run_v2.sh`: runs it once, only from a committed protocol, and records the commit.
- `src/v2.py`: verdicts (confirmed, not confirmed, reversed) from the 95% intervals.
- `score.py --pair A:B`: skill of one model against another with the same bootstrap, and the share of days
  on which A beats B.
- Dashboard: tabs for geomagnetic activity and the post-hoc models.

### Changed
- README: the three-day mean is described as a hypothesis (it was not compared with the blend under the
  bootstrap), and the low-latitude result of 2024 is stated (the blend did not beat persistence there).

## 0.2.0

Review release. The frozen scoring is unchanged; a copy of the v0.1.0 scoring loop in `tests/test_score.py`
checks that every frozen number comes out identical. The results were regenerated with this version: frozen numbers unchanged, band numbers corrected.

### Fixed
- Latitude bands: the low band contained the 30S point. Bands now come from the point list by absolute
  latitude; the old grouping is kept as `by_band_rmse_v010_grouping`.
- A missing map stopped the run; such days are now skipped and listed (`skipped_days`).
- The IONEX reader did not check map epochs, so a file with a missing or extra map would have been read with
  every epoch shifted; it now checks them (and subsamples finer files, such as 1-hourly maps).
- `fetch.py` crashed when `data/` did not exist and could leave a partial file; it now creates the folder,
  retries and writes atomically. `klob_fetch.py` ran on import and parsed coefficients by splitting on spaces;
  it now uses fixed columns and handles RINEX 2 and 3 headers.
- Skill no longer divides by zero when the reference error is zero.
- CI ran no real test (both needed downloaded data); tests now use fixtures and run in CI on three Python versions.

### Added
- `src/points.py`: point table of the maps, so anyone can rescore without downloading the maps.
- `src/score.py`: `--points`, `--exploratory`, `--kp`, `--history-data`, `--extra`; MAE interval and RMSE per
  point, per epoch and per month. Everything beyond the frozen four models is labelled post-hoc.
- `src/klobuchar.py`, `src/models.py`: the Klobuchar model and the forecasts as tested functions.
- `src/kp_fetch.py`, `src/plot.py`, `scripts/reproduce.sh`, `scripts/collect_results.sh`.
- `scripts/check_preregistration.sh`: checks from git history that the protocol and scorer were committed
  before the frozen test result.
- `scripts/rtklib_check/`: independent comparison of the IONEX reader and the Klobuchar model with RTKLIB
  (needs a C compiler; both agree with RTKLIB).
- Tests: real IGS maps (4 and 5 December 2010) and a real GPS navigation header (28 April 2021) as fixtures,
  frozen-number equivalence with v0.1.0, no look-ahead, missing days, bands, Kp classes, point table round trip.
- Dashboards: `docs/dashboard.html` and `dashboard/app.py`.
- README: two more limits (shared map errors favour the map-based forecasts; final maps are not available in
  real time). PROTOCOL.md: amendments section.

## 0.1.0

First version: protocol, scorer, development and frozen test results.
