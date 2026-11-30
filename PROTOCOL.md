# Scoring protocol (written before any model was run)

Question: how well do simple 24-hour forecasts of vertical TEC do, and is anything hard to beat?

Truth: ESA/ESOC final global ionosphere maps (IONEX, 2-hourly, open, no login), `ESA0OPSFIN_*_GIM.INX.gz`.

Forecast task: at 00:00 UTC of day D+1, using only maps up to the end of day D, forecast VTEC for the 12 two-hourly epochs of day D+1.

Grid points (fixed now): 12 points chosen to span latitude bands and include North Africa:
(0N,31E) (15N,31E) (30N,31E) (45N,31E) (60N,31E) (-30N,31E) (30N,-9E) (30N,75E) (0N,-60E) (30N,-100E) (45N,10E) (-15N,135E).

Models:
1. Persistence: value at the same epoch on day D.
2. Climatology: median of the same epoch over days D-26..D.
3. Klobuchar: broadcast GPS model using that day's broadcast alpha/beta (converted to vertical TEC at L1).
4. Persistence-climatology blend: climatology times the ratio (day D mean / day D climatology mean), ratio clipped to [0.5, 2].

No parameter in these models is fitted. The only choices (27-day window, clip range, grid points) are fixed above.

Metrics: RMSE and MAE in TECU per model, overall and per latitude band; skill score = 1 - RMSE_model / RMSE_persistence. 95% intervals by bootstrap over days (block length 7).

Splits: development period 2024 (code testing only, nothing tuned). Frozen test period 2025-01-01 to 2025-10-31, run once after code is final. Anything added after seeing test results is labelled post-hoc.

Failures stay in the report.

## Amendments after the frozen test (v0.2.0)

Added after the 2025 results had been seen. They do not change any frozen number.

- Latitude bands are defined by absolute latitude: low |lat| <= 15, mid 30 to 45, high 60. The v0.1.0 code had put the 30S point in the low band.
- A day is scored only if its truth map, all 27 history maps and the Klobuchar coefficients exist; other days are listed as skipped. (No day of the frozen runs was missing.)
- Post-hoc analyses, reported separately and labelled as such: two more baselines (value 27 days before the target day; mean of the last three days), scores by geomagnetic activity (daily maximum Kp of the target day: < 4, 4 to < 5, >= 5), forecasts made from rapid maps against the final maps, and external forecasts given as IONEX files.
