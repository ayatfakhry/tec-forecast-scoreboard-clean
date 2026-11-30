#!/usr/bin/env bash
# Independent check against RTKLIB (https://github.com/tomojitakasu/RTKLIB): reads the IGS map fixture with
# RTKLIB's IONEX reader and computes the Klobuchar delay with RTKLIB's ionmodel, then compares with src/.
# Needs git and a C compiler (gcc or clang). Downloads only the three RTKLIB source files it needs.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
git clone -q --depth 1 --filter=blob:none --sparse https://github.com/tomojitakasu/RTKLIB.git "$WORK/rtklib"
(cd "$WORK/rtklib" && git sparse-checkout set --no-cone /src/rtkcmn.c /src/rtklib.h /src/ionex.c)
CC="${CC:-cc}"
"$CC" -O1 -w -I"$WORK/rtklib/src" "$HERE/rtklib_ref.c" "$WORK/rtklib/src/ionex.c" "$WORK/rtklib/src/rtkcmn.c" -lm -o "$WORK/ref"
gzip -dc "$ROOT/tests/fixtures/igrg3380.10i.gz" > "$WORK/igrg3380.10i"
"$WORK/ref" tec "$WORK/igrg3380.10i" > "$WORK/nodes.csv"
"$WORK/ref" klob > "$WORK/klob.csv"
python "$HERE/compare.py" "$WORK/nodes.csv" "$WORK/klob.csv"
