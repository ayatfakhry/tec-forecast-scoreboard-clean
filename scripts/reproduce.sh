#!/usr/bin/env bash
# Rebuild everything from open data. About 670 daily map files (roughly 0.3 MB each) are downloaded.
#   scripts/reproduce.sh          frozen results (results/dev2024.json, results/test2025.json), the point table and figure
#   scripts/reproduce.sh extra    also the post-hoc analyses (results/posthoc_*.json)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data results figures
python src/fetch.py 2024-01-01 2024-12-31
python src/fetch.py 2025-01-01 2025-10-31
python src/klob_fetch.py 2024-01-01 2024-12-31 data/klob2024.json
python src/klob_fetch.py 2025-01-01 2025-10-31 data/klob2025.json
python src/score.py 2024-02-01 2024-12-31 development results/dev2024.json
python src/score.py 2025-01-01 2025-10-31 frozen_test results/test2025.json
python src/points.py data 2024-01-01 2025-10-31 results/points_2024_2025.csv.gz
python src/plot.py
if [ "${1:-}" = extra ]; then
  python src/kp_fetch.py data/kp.txt
  python src/score.py 2025-01-01 2025-10-31 posthoc_test results/posthoc_test2025.json --exploratory --kp data/kp.txt
  python src/score.py 2024-02-01 2024-12-31 posthoc_dev results/posthoc_dev2024.json --exploratory --kp data/kp.txt
fi
pytest -q
