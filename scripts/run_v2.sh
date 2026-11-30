#!/usr/bin/env bash
# Run the preregistered v2 test (PROTOCOL_v2.md). Refuses to run unless PROTOCOL_v2.md and src/ are committed
# and unchanged, and records the commit in results/test2026_v2_run.json.
#   scripts/run_v2.sh                 final maps as forecast inputs (primary)
#   RAPID_TEMPLATE='<ESA rapid file name with {y} and {doy}>' scripts/run_v2.sh   also the rapid-map variant
set -euo pipefail
cd "$(dirname "$0")/.."
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "not a git clone: the preregistration cannot be recorded"; exit 1; }
git ls-files --error-unmatch PROTOCOL_v2.md >/dev/null 2>&1 || { echo "commit and push PROTOCOL_v2.md first"; exit 1; }
if ! git diff --quiet HEAD -- PROTOCOL_v2.md src/; then echo "PROTOCOL_v2.md or src/ has uncommitted changes"; exit 1; fi
if [ -e results/test2026_v2.json ]; then echo "results/test2026_v2.json exists: the v2 test runs once"; exit 1; fi
COMMIT=$(git rev-parse HEAD)
PROTO_DATE=$(git log --diff-filter=A --format=%aI -- PROTOCOL_v2.md | tail -1)
mkdir -p data results
python src/fetch.py 2025-10-01 2026-10-31
python src/klob_fetch.py 2025-10-01 2026-10-31 data/klob2026.json
python src/kp_fetch.py data/kp.txt
python src/score.py 2025-11-01 2026-10-31 frozen_test_v2 results/test2026_v2.json \
  --klob data/klob2026.json --exploratory --kp data/kp.txt --pair mean3:blend
if [ -n "${RAPID_TEMPLATE:-}" ]; then
  python src/fetch.py 2025-10-01 2026-10-31 data_rapid "$RAPID_TEMPLATE"
  python src/score.py 2025-11-01 2026-10-31 frozen_test_v2_rapid results/test2026_v2_rapid.json \
    --klob data/klob2026.json --exploratory --pair mean3:blend --history-data data_rapid
fi
python src/points.py data 2025-10-01 2026-10-31 results/points_2025_2026.csv.gz
python - "$COMMIT" "$PROTO_DATE" <<'PY'
import datetime as dt, json, sys
json.dump({"commit": sys.argv[1], "protocol_v2_first_committed": sys.argv[2],
           "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")},
          open("results/test2026_v2_run.json", "w"), indent=1)
PY
python src/v2.py results/test2026_v2.json | tee results/test2026_v2_verdicts.txt
echo "done: results/test2026_v2.json"
