#!/usr/bin/env python3
"""Summarise the conversion experiment produced by run_conversion_experiment.sh.

Usage (from the repository root):
    python3 scripts/summarize_conversion.py [path/to/results.csv]

Prints the success rate with its exact denominator, the breakdown of
non-successful contracts, and the most frequent error messages in their logs
(a starting point for the failure taxonomy). Uses only the standard library.
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

results = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("experiment_output/conversion/results.csv")
logs_dir = results.parent / "logs"

with results.open(newline="") as f:
    rows = list(csv.DictReader(f))

total = len(rows)
status = Counter(r["status"] for r in rows)
ok = status["success"]

skipped = status["skipped_stateless"]
print(f"Contracts attempted          : {total}")
for s in ("success", "skipped_stateless", "failed", "timeout"):
    print(f"{s:<29}: {status[s]} ({100 * status[s] / total:.2f}%)")
print(f"\nSuccess rate, all contracts               : {ok}/{total} = {100 * ok / total:.2f}%")
if total - skipped:
    print(f"Success rate, stateful contracts only     : {ok}/{total - skipped} = "
          f"{100 * ok / (total - skipped):.2f}%")
print(f"Not failed (success + skipped stateless)  : {ok + skipped}/{total} = "
      f"{100 * (ok + skipped) / total:.2f}%")

facets = [int(r["num_facets"]) for r in rows if r["status"] == "success"]
if facets:
    facets.sort()
    print(f"Facets per converted contract: median {facets[len(facets) // 2]}, "
          f"min {facets[0]}, max {facets[-1]}")

# First error line in each failing log, with addresses/numbers normalised,
# so similar failures group together.
errors = Counter()
for r in rows:
    if r["status"] in ("success", "skipped_stateless"):
        continue
    log = logs_dir / f"{r['contract']}.log"
    text = log.read_text(errors="replace") if log.exists() else ""
    m = re.search(r"^\s*(\w*Error\b.*)$", text, re.MULTILINE)
    key = m.group(1) if m else ("timeout" if r["status"] == "timeout" else "no error message")
    key = re.sub(r"0x[0-9a-fA-F]+|\d+", "N", key)[:120]
    errors[key] += 1

if errors:
    print("\nMost frequent failure messages:")
    for msg, n in errors.most_common(15):
        print(f"{n:6d}  {msg}")
