#!/usr/bin/env python3
"""Reproduce every survey number reported in the paper (Section 3.2).

Usage:
  python3 survey/survey_analysis.py [survey/survey_responses_anonymised.csv]

Multiple-choice answers are stored as comma-separated option labels; an option
is counted when its label appears in a respondent's answer. Percentages use all
51 respondents as the denominator. 95% confidence intervals are Wilson intervals.
"""
import math
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "survey_responses_anonymised.csv")

QUESTIONS = {
    "Q6 Blockchain protocols worked with": (
        "Which Blockchain Protocols have you worked with?",
        ["Ethereum", "Hyperledger", "Solana", "Multichain", "Corda"]),
    "Q11 Upgrade patterns implemented": (
        "Which of the below upgrade patterns have you implemented?",
        ["Universal Upgradable Proxy Standard", "Diamond Proxy Pattern", "Data Separation",
         "Strategy Patterns", "Transparent Proxy pattern", "Simple Delegate Proxy Pattern",
         "Beacon Proxy Pattern"]),
    "Q12 Applications that warrant upgradeability": (
        "Which are the applications that warrant upgradability in smart contracts?",
        ["Decentralized Finance", "Governance Systems", "Tokenization Platforms", "Gaming Platform",
         "Supply Chain", "Voting Platform", "Social Media"]),
    "Q13 Preventing unauthorized upgrades": (
        "How do you prevent unauthorized upgrades?",
        ["Access Control", "Multisignature Wallets", "Event Logging and Monitoring"]),
    "Q17 Difficulties implementing the Diamond pattern": (
        "What difficulties are faced when implementing the  Diamond Proxy Pattern?",
        ["Complex to Implement", "Increased Gas Cost", "Large Learning Curve", "Lack of Resources"]),
}


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def main():
    df = pd.read_csv(CSV)
    n = len(df)
    print(f"Respondents: {n}")
    print("Profession:", df["Profession"].value_counts().to_dict())
    print("Years of experience (as entered):", df["Years of experience"].astype(str).value_counts().to_dict())
    age = pd.to_numeric(df["Age"].astype(str).str.extract(r"(\d+)")[0], errors="coerce")
    print(f"Age: answered {age.notna().sum()}, range {age.min():.0f}-{age.max():.0f}, median {age.median():.0f}")
    print("Worked with upgradeable contracts:", df["Have you worked with upgradeable smart contracts?"].value_counts().to_dict())
    print("Used ERC-2535 Diamond:", df["Have you used the ERC 2535 Diamond, multi-facet proxy?"].value_counts().to_dict())

    for title, (col, options) in QUESTIONS.items():
        s = df[col].fillna("").astype(str)
        print(f"\n{title} (answered {(s.str.strip() != '').sum()} of {n})")
        for o in options:
            k = int(s.str.contains(re.escape(o), case=False).sum())
            lo, hi = wilson(k, n)
            print(f"  {o:40s} {k:3d}  {100*k/n:5.1f}%  95% CI {lo:4.1f}-{hi:4.1f}%")
    sel = df["Which Blockchain Protocols have you worked with?"].astype(str).str.strip(", ").str.count(",") + 1
    print("\nQ6 protocols selected per respondent:", sel.value_counts().sort_index().to_dict())

    for col in ("In case an upgrade occurs, how likely are you to notify the users?",
                "How likely are you to use the Diamond Proxy Pattern"):
        s = df[col].dropna()
        print(f"\n{col} (1 = very likely, 5 = extremely unlikely; answered {len(s)}):",
              s.astype(int).value_counts().sort_index().to_dict())


if __name__ == "__main__":
    main()
