#!/usr/bin/env bash
# Shows when the protocol, the scoring code and the frozen test result were first committed, and checks
# that the protocol and scorer came first. Run inside the git clone of the repository.
set -euo pipefail
cd "$(dirname "$0")/.."
first() { git log --diff-filter=A --format="%H %aI" -- "$1" | tail -1; }
for f in PROTOCOL.md src/score.py results/test2025.json; do
  printf "%-24s first commit: %s\n" "$f" "$(first "$f" | cut -d' ' -f2)"
done
p=$(first PROTOCOL.md | cut -d' ' -f2); s=$(first src/score.py | cut -d' ' -f2); t=$(first results/test2025.json | cut -d' ' -f2)
if [[ -z "$t" ]]; then echo "results/test2025.json has no commit"; exit 1; fi
if [[ "$p" < "$t" && "$s" < "$t" ]]; then
  echo "OK: protocol and scorer were committed before the frozen test result."
else
  echo "NOT CONFIRMED: the protocol or the scorer was first committed after the test result."; exit 1
fi
echo; echo "Changes to PROTOCOL.md and src/score.py after the test result:"
git log --format="%h %aI %s" --since="$t" -- PROTOCOL.md src/score.py || true
