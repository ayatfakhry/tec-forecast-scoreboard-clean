# Scoring protocol v2 (written before the v2 test period was scored)

Why a second protocol: in the post-hoc analysis of the 2025 test, the mean of the last three days
(`mean3`) beat the preregistered blend in both periods and in every activity class. A post-hoc winner is a
hypothesis, not a result. This protocol fixes, before any data of the new period is scored, how it will be
tested on a year nobody has scored.

Status: this file must be committed (and pushed) before `scripts/run_v2.sh` is run. The script refuses to
run otherwise and records the commit it ran from.

## Test period
2025-11-01 to 2026-10-31 (365 days). No forecast for any day of this period has been scored before this
file was committed. History maps from October 2025 are used only as model inputs.

## Everything else is unchanged from PROTOCOL.md
Truth (ESA/ESOC final maps), the 12 grid points, the 12 two-hourly epochs, the forecast time (00 UTC, maps up
to the end of the previous day), RMSE/MAE/skill, the block bootstrap (7-day blocks, 1000 draws, seed 0),
the bands by absolute latitude (amendment of v0.2.0) and the rule for skipped days.

## Models
1. Persistence, 2. 27-day median, 3. Klobuchar, 4. Blend: exactly as in PROTOCOL.md.
5. `mean3`: mean of the same epoch over days D-2, D-1 and D.
6. `recurrence27`: the same epoch on day D-26 (reported, not a hypothesis).
No parameter is fitted or changed.

## Hypotheses, decided in advance
- H1: `mean3` beats persistence: the 95% interval of its skill against persistence lies above 0.
- H2: the blend still beats persistence (replication of the 2025 result): same criterion.
- H3: `mean3` beats the blend: the 95% interval of the skill of `mean3` against the blend lies above 0.
  If the interval contains 0, the report says the two cannot be told apart. It does not say that `mean3` is better.
Each hypothesis is reported as confirmed, not confirmed, or reversed (interval entirely below 0).

## Secondary, descriptive only
RMSE by band, by geomagnetic activity (daily maximum Kp < 4, 4 to < 5, >= 5) and by month, and the share of
days on which `mean3` beats the blend. If ESA rapid maps are available, the same models with forecast inputs
from rapid maps (truth unchanged).

## Reporting
All results go into `results/test2026_v2.json` and the README, whatever they show. Anything added after this
run is labelled post-hoc.
