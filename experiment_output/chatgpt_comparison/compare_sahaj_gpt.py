#!/usr/bin/env python3
"""Static comparison of Sahaj and GPT-4o Diamond conversions.

Reproduces the Sahaj vs GPT-4o table and figure in the paper directly from
the contract files in this folder; no numbers are typed in by hand.

Folder layout (relative to this script, or to the folder given as argument):
  original/<Name>.sol          original contracts
  sahaj/<Name>/*.sol           Sahaj output (facets + TestLib)
  chatgpt/<Name>/*.sol         GPT-4o output
  categorized_contract_csv/    optional: contract categories (one CSV per category)
  ../conversion/results.csv    optional: Sahaj conversion status per contract

Usage:
  python3 compare_sahaj_gpt.py [FOLDER]

Outputs (written to FOLDER):
  comparison_table.csv         one row per contract
  sahaj_vs_gpt.pdf / .png      figure
  and a summary printed to the console.

Metrics (identical for both tools):
  functions    : names of function definitions that have a body (interface
                 declarations ending in ';' are not counted), comments removed
  kept_pct     : share of the original's function names present in the output
  loc          : non-blank lines after removing comments, summed over the compared files
Only facet/contract-logic files are compared. The standard Diamond files in
the GPT-4o folders (Diamond*, Lib*, Ownership*) are one shared copy placed in
every folder, so they are excluded from both measures. Sahaj output contains
facets and TestLib only.
"""
import csv
import os
import re
import statistics
import sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(__file__))
FUNC = re.compile(r"\bfunction\s+([A-Za-z_]\w*)\s*\([^)]*\)[^;{]*\{")
DIAMOND_BOILERPLATE = ("diamond", "lib", "ownership")


def read(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.read()


def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def loc(src):
    return sum(1 for line in strip_comments(src).splitlines() if line.strip())


def functions(src):
    return set(FUNC.findall(strip_comments(src)))


def find_dir(parent, name):
    """Case-insensitive folder lookup (e.g. AIC_Staking vs AIC_STAKING)."""
    if not os.path.isdir(parent):
        return None
    for d in os.listdir(parent):
        if d.lower() == name.lower() and os.path.isdir(os.path.join(parent, d)):
            return os.path.join(parent, d)
    return None


def analyse_output(folder, skip_boilerplate):
    """Facet files only: the standard Diamond files are identical across all
    GPT-4o folders (one shared copy), so they are not per-contract output."""
    files = sorted(f for f in os.listdir(folder) if f.endswith(".sol")
                   and not (skip_boilerplate and f.lower().startswith(DIAMOND_BOILERPLATE)))
    total_loc, funcs = 0, set()
    for f in files:
        src = read(os.path.join(folder, f))
        total_loc += loc(src)
        funcs |= functions(src)
    return len(files), total_loc, funcs


def load_categories():
    cats, d = {}, os.path.join(ROOT, "categorized_contract_csv")
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".csv"):
                for row in csv.DictReader(open(os.path.join(d, f))):
                    cats.setdefault(os.path.splitext(row["Filename"])[0].lower(), f[:-4].title())
    return cats


def load_status():
    p = os.path.normpath(os.path.join(ROOT, "..", "conversion", "results.csv"))
    if not os.path.exists(p):
        return {}
    return {r["contract"].lower(): r["status"] for r in csv.DictReader(open(p))}


def unpack_data():
    """The contract folders ship as data.zip; extract it on first run."""
    archive = os.path.join(ROOT, "data.zip")
    if not os.path.isdir(os.path.join(ROOT, "original")) and os.path.exists(archive):
        import zipfile
        with zipfile.ZipFile(archive) as z:
            z.extractall(ROOT)
        print(f"Extracted {archive}")


def main():
    unpack_data()
    cats, status = load_categories(), load_status()
    rows, skipped = [], []
    for f in sorted(os.listdir(os.path.join(ROOT, "original"))):
        if not f.endswith(".sol"):
            continue
        name = f[:-4]
        s_dir, g_dir = find_dir(os.path.join(ROOT, "sahaj"), name), find_dir(os.path.join(ROOT, "chatgpt"), name)
        if not g_dir:
            skipped.append(name)
            continue
        osrc = read(os.path.join(ROOT, "original", f))
        ofun = functions(osrc)
        s_files, s_loc, s_fun = analyse_output(s_dir, False) if s_dir else (0, 0, set())
        g_files, g_loc, g_fun = analyse_output(g_dir, True)
        # Status comes from the Sahaj output in this folder; results.csv is only
        # used to explain an empty output (stateless contract left unchanged).
        if s_files:
            st = "converted"
        elif not status or status.get(name.lower()) == "skipped_stateless":
            st = "unchanged_stateless"
        else:
            st = "no_output"
        unchanged = st == "unchanged_stateless"
        pct = lambda kept: round(100 * len(ofun & kept) / len(ofun), 1) if ofun else 100.0
        rows.append({
            "contract": name,
            "category": cats.get(name.lower(), "Unknown"),
            "original_loc": loc(osrc),
            "original_functions": len(ofun),
            "sahaj_status": "unchanged_stateless" if unchanged else st,
            "sahaj_files": s_files,
            "sahaj_loc": s_loc,
            # A stateless contract is left as-is, so all its functions are kept.
            "sahaj_kept_pct": 100.0 if unchanged else pct(s_fun),
            "gpt_files": g_files,
            "gpt_loc": g_loc,
            "gpt_kept_pct": pct(g_fun),
        })

    out = os.path.join(ROOT, "comparison_table.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    n = len(rows)
    conv = [r for r in rows if r["sahaj_status"] != "unchanged_stateless"]
    print(f"Contracts compared: {n}" + (f" (no GPT-4o output: {', '.join(skipped)})" if skipped else ""))
    print(f"Sahaj: converted {len(conv)}, left unchanged (stateless) {n - len(conv)}")
    for tool, sub in (("Sahaj (converted only)", conv), ("GPT-4o (all)", rows), ("GPT-4o (same contracts as Sahaj converted)", conv)):
        key = "sahaj_kept_pct" if tool.startswith("Sahaj") else "gpt_kept_pct"
        v = [r[key] for r in sub]
        if v:
            print(f"{tool:45s} functions kept: median {statistics.median(v):.0f}%, "
                  f"all kept {sum(x == 100 for x in v)}/{len(v)}, none kept {sum(x == 0 for x in v)}/{len(v)}")
    print(f"Facet files per contract: GPT-4o {sorted(set(r['gpt_files'] for r in rows))}, "
          f"Sahaj (converted) median {statistics.median(r['sahaj_files'] for r in conv):.0f}")
    print(f"LoC (converted contracts), median: original {statistics.median(r['original_loc'] for r in conv):.0f}, "
          f"Sahaj {statistics.median(r['sahaj_loc'] for r in conv):.0f}, GPT-4o {statistics.median(r['gpt_loc'] for r in conv):.0f}")
    print(f"Wrote {out}")
    plot(rows, conv)


def plot(rows, conv):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed; skipping figure")
        return
    SAHAJ, GPT, INK, MUTED = "#257de0", "#f47230", "#191919", "#666666"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                         "xtick.color": MUTED, "ytick.color": MUTED, "pdf.fonttype": 42})
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4))

    # (a) share of original functions kept, on the contracts Sahaj converted
    buckets = ["None (0%)", "Some", "All (100%)"]
    def bucket(v):
        return 0 if v == 0 else 2 if v == 100 else 1
    s = [sum(bucket(r["sahaj_kept_pct"]) == i for r in conv) for i in range(3)]
    g = [sum(bucket(r["gpt_kept_pct"]) == i for r in conv) for i in range(3)]
    x, w = range(3), 0.38
    bs = a.bar([i - w / 2 - 0.01 for i in x], s, w, color=SAHAJ, label="Sahaj", hatch="//", edgecolor="white", linewidth=0)
    bg = a.bar([i + w / 2 + 0.01 for i in x], g, w, color=GPT, label="GPT-4o", hatch="xx", edgecolor="white", linewidth=0)
    for bars in (bs, bg):
        for r in bars:
            a.annotate(str(int(r.get_height())), (r.get_x() + r.get_width() / 2, r.get_height()),
                       ha="center", va="bottom", fontsize=9, color=INK, xytext=(0, 2), textcoords="offset points")
    a.set_xticks(list(x), buckets)
    a.set_xlabel("Original functions kept in the output")
    a.set_ylabel(f"Contracts (n = {len(conv)})")
    a.set_title("(a) Functionality preserved", loc="left", color=INK)

    # (b) output size against original size, all contracts
    def fit(r):
        return r["sahaj_status"] != "unchanged_stateless"
    a_loc = [r["original_loc"] for r in rows]
    lim = max(max(a_loc), max(r["gpt_loc"] for r in rows), max(r["sahaj_loc"] for r in rows)) * 1.05
    b.plot([0, lim], [0, lim], color=MUTED, linewidth=1, linestyle="--", zorder=1)
    b.text(lim * 0.98, lim * 0.82, "same size", ha="right", va="top", fontsize=8, color=MUTED, rotation=0)
    b.scatter([r["original_loc"] for r in rows if fit(r)], [r["sahaj_loc"] for r in rows if fit(r)],
              s=36, color=SAHAJ, marker="o", edgecolor="white", linewidth=1, label="Sahaj", zorder=3)
    b.scatter([r["original_loc"] for r in rows if fit(r)], [r["gpt_loc"] for r in rows if fit(r)],
              s=40, color=GPT, marker="^", edgecolor="white", linewidth=1, label="GPT-4o", zorder=2)
    b.set_xlim(0, lim)
    b.set_ylim(0, lim)
    b.set_xlabel("Original contract (lines of code)")
    b.set_ylabel("Facet code in output (lines of code)")
    b.set_title("(b) Facet code vs original size", loc="left", color=INK)

    for ax in (a, b):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
        ax.set_axisbelow(True)
    a.legend(frameon=False)
    b.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(ROOT, f"sahaj_vs_gpt.{ext}"), dpi=200)
    print("Wrote sahaj_vs_gpt.pdf and sahaj_vs_gpt.png")


if __name__ == "__main__":
    main()
