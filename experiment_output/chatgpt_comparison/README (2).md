# Sahaj vs GPT-4o: static comparison

This folder holds the data and script for the comparison between Sahaj and
GPT-4o in the paper.

All contract files are in `data.zip`; the script extracts it on first run.

- `original/`: the original contracts
- `sahaj/`: Sahaj's output for each contract (facets and `TestLib.sol`)
- `chatgpt/`: GPT-4o's output for each contract, generated with ChatGPT
  (default model GPT-4o) in May 2025
- `categorized_contract_csv/`: contract categories
- `compare_sahaj_gpt.py`: computes every number and the figure from the files above

## Reproduce

```bash
pip install matplotlib
python3 experiment_output/chatgpt_comparison/compare_sahaj_gpt.py
```

The script writes `comparison_table.csv` (one row per contract) and
`sahaj_vs_gpt.pdf`/`.png`, and prints the summary reported in the paper.
If `experiment_output/conversion/results.csv` is present, the script uses it
to mark contracts that Sahaj leaves unchanged because they have no state
variables.

## What is measured

The same measures are applied to both tools:

- **Functions kept:** the share of the original contract's function names
  (definitions with a body) that appear in the converted output. This is a
  static check: it does not test whether the functions behave identically.
- **Lines of code:** non-blank, non-comment lines in the facet files.

Only facet (contract-logic) files are compared. The standard Diamond files in
each `chatgpt/` folder (`Diamond*`, `Lib*`, `Ownership*`) are one shared copy
placed in every folder, so they are excluded from both measures.

`prompt.md` lists the prompts given to ChatGPT.
