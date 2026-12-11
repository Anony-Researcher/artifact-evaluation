#!/usr/bin/env python3
"""Reproduce the Arbiter numbers reported in the paper (Section 4.1 and EQ1).

Usage:
  python3 arbiter/arbiter_analysis.py [arbiter/V5contract_analysis_static.csv]

Applies the Arbiter rules implemented in arbiter_suggester.py to the metrics
of the 7,023 contracts and prints:
  1. the recommendation counts and per-class medians (Table 6),
  2. where each threshold falls in the dataset distribution (percentile),
  3. which metric triggered each Diamond / Proxy recommendation,
  4. a sensitivity analysis: all thresholds scaled by 0.8-1.2,
  5. deployment-cost comparisons, with their denominators.
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "V5contract_analysis_static.csv")
GAS = "Regular Gas Used"

# Thresholds exactly as in arbiter_suggester.py
DIAMOND = {"function_count": 45, "lines_of_code": 500, GAS: 4_500_000}
PROXY = {"function_count": 25, "state_var_count": 7, "lines_of_code": 350, GAS: 3_200_000}


def recommend(df, k=1.0):
    """Diamond if any Diamond threshold is exceeded, else Proxy if any Proxy
    threshold is exceeded, else Regular. k scales every threshold."""
    val = {m: df[m].fillna(0) for m in set(DIAMOND) | set(PROXY)}
    d = pd.Series(False, index=df.index)
    for m, t in DIAMOND.items():
        d |= val[m] > t * k
    p = pd.Series(False, index=df.index)
    for m, t in PROXY.items():
        p |= val[m] > t * k
    return pd.Series("Regular", index=df.index).mask(p, "Proxy").mask(d, "Diamond")


def main():
    df = pd.read_csv(CSV)
    df.columns = df.columns.str.strip()
    n = len(df)
    rec = recommend(df)
    if "Arbiter Suggestion" in df:
        agree = (rec == df["Arbiter Suggestion"]).mean()
        print(f"Rules reproduce the stored suggestions for {agree:.1%} of {n} contracts\n")

    print("1. Recommendations and per-class medians")
    for cls in ("Diamond", "Proxy", "Regular"):
        g = df[rec == cls]
        print(f"  {cls:8s} {len(g):5d} ({len(g)/n:5.1%})  functions {g.function_count.median():4.0f}  "
              f"state vars {g.state_var_count.median():3.0f}  LoC {g.lines_of_code.median():4.0f}  "
              f"deploy gas {g[GAS].median()/1e6:4.2f}M")

    print("\n2. Threshold positions in the dataset (share of contracts at or below)")
    for label, rules in (("Proxy", PROXY), ("Diamond", DIAMOND)):
        for m, t in rules.items():
            print(f"  {label:8s} {m:16s} > {t:>9,}  -> {(df[m].dropna() <= t).mean():5.1%} percentile")

    print("\n3. Metrics that triggered each recommendation (a contract can trigger several)")
    for cls, rules in (("Diamond", DIAMOND), ("Proxy", PROXY)):
        g = df[rec == cls]
        print(f"  {cls}: " + ", ".join(f"{m} {int((g[m].fillna(0) > t).sum())}" for m, t in rules.items()))

    print("\n4. Sensitivity: all thresholds scaled by k")
    for k in (0.8, 0.9, 1.1, 1.2):
        r = recommend(df, k)
        flips = int(((rec == "Regular") & (r == "Diamond")).sum() + ((rec == "Diamond") & (r == "Regular")).sum())
        c = r.value_counts()
        print(f"  k={k}: Diamond {c.get('Diamond', 0):5d}  Proxy {c.get('Proxy', 0):5d}  Regular {c.get('Regular', 0):5d}  "
              f"unchanged {(r == rec).mean():5.1%}  Regular<->Diamond flips {flips}")

    print("\n5. Deployment cost (only contracts with the needed gas measurements)")
    both = df.dropna(subset=[GAS, "Diamond GasUsed"])
    print(f"  Median deploy gas, {len(both)} contracts with Regular and Diamond measured: "
          f"Regular {both[GAS].median()/1e6:.2f}M, Diamond {both['Diamond GasUsed'].median()/1e6:.2f}M")
    for cls, col in (("Diamond", "Diamond GasUsed"), ("Proxy", "Proxy Gas Used")):
        g = df[rec == cls].dropna(subset=[GAS, col])
        print(f"  {cls}-recommended contracts cheaper to deploy than Regular: "
              f"{int((g[col] < g[GAS]).sum())}/{len(g)} ({(g[col] < g[GAS]).mean():.1%})")


if __name__ == "__main__":
    main()
