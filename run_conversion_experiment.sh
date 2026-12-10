#!/usr/bin/env bash
# Reproduces the conversion experiment reported in the paper (Section 5):
# runs Sahaj's converter on every contract in the 7,023-contract dataset and
# records, for each contract, whether conversion succeeded.
#
# Usage (from the repository root):
#   bash scripts/run_conversion_experiment.sh [JOBS] [TIMEOUT_SECONDS]
#
#   JOBS             parallel conversions (default: number of CPU cores)
#   TIMEOUT_SECONDS  time limit per contract (default: 60)
#
# Requirements: Node.js >= 18, GNU coreutils (timeout), xargs.
# Run `npm install` inside auto_convert/ once before using this script.
#
# Output (in experiment_output/conversion/):
#   results.csv   one row per contract: contract,exit_code,num_facets,status
#   logs/         the converter's full output for each contract
#   diamonds/     the generated Diamond contracts (<Name>facets/ folders)
#
# Status per contract:
#   success            converter exits with code 0 within the time limit and
#                      writes at least one facet file
#   skipped_stateless  contract has no state variables, so the converter
#                      deliberately leaves it as a regular contract
#   timeout            exceeded the time limit
#   failed             anything else (crash, parse error, no facets written)
# This measures the conversion step only; it does not compile, deploy or
# test the generated contracts.
# Then run: python3 scripts/summarize_conversion.py

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATASET="$ROOT/arbiter/processed_v5(7024contracts)"
CONVERTER_DIR="$ROOT/auto_convert"
OUT="$ROOT/experiment_output/conversion"

JOBS="${1:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2)}"
TIMEOUT="${2:-60}"

if [ ! -d "$CONVERTER_DIR/node_modules" ]; then
  echo "Run 'npm install' inside auto_convert/ first." >&2
  exit 1
fi

rm -rf "$OUT"
mkdir -p "$OUT/logs" "$OUT/diamonds"
echo "contract,exit_code,num_facets,status" > "$OUT/results.csv"

TOTAL=$(find "$DATASET" -maxdepth 1 -name '*.sol' | wc -l | tr -d ' ')
echo "Converting $TOTAL contracts with $JOBS parallel jobs, ${TIMEOUT}s timeout each..."

convert_one() {
  local file="$1" name rc nf status
  name="$(basename "$file" .sol)"
  # The converter treats the file name as the core contract name (Solidity style guide).
  set +e
  (cd "$CONVERTER_DIR" && timeout "$TIMEOUT" node auto-convert.js "$file" "$OUT/diamonds/") \
    > "$OUT/logs/$name.log" 2>&1
  rc=$?
  set -e
  nf=$(find "$OUT/diamonds/${name}facets" -maxdepth 1 -name '*Facet.sol' 2>/dev/null | wc -l | tr -d ' ')
  if [ "$rc" -eq 0 ] && [ "$nf" -gt 0 ]; then
    status=success
  elif [ "$rc" -eq 0 ] && grep -q "no state variables" "$OUT/logs/$name.log"; then
    # The converter deliberately leaves stateless contracts unconverted.
    status=skipped_stateless
  elif [ "$rc" -eq 124 ]; then
    status=timeout
  else
    status=failed
  fi
  echo "$name,$rc,$nf,$status" >> "$OUT/results.csv"
}
export -f convert_one
export OUT CONVERTER_DIR TIMEOUT

find "$DATASET" -maxdepth 1 -name '*.sol' -print0 \
  | xargs -0 -n1 -P "$JOBS" bash -c 'convert_one "$0"'

echo "Done. Results in experiment_output/conversion/results.csv"
echo "Summarise with: python3 scripts/summarize_conversion.py"
