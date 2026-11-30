#!/usr/bin/env bash
# Pack what a run produced (results/, figures/, the check outputs) into one zip to share.
set -euo pipefail
cd "$(dirname "$0")/.."
out="tec-results-$(date +%Y%m%d).zip"
{ scripts/check_preregistration.sh 2>&1 || true; } > results/preregistration_check.txt
zip -qr "$out" results figures
echo "wrote $out"
