# PR #64 review experiments

Inputs are the PR's private Gemini journals (ignored `data/gemini-free-100/`) and the pinned datasets. Raw Gemini answers aren't committed; these files hold aggregates only.

- `analyze.py <pr-checkout> <data-dir> <journal-copies> <out>`: error by batch size, position and class mix; confusions. It writes `<dataset>-labels.json`, which stays local. Output: `analyze.txt`.
- `systematic.py <out>`: share of errors that follow a misread label. Output: `systematic.txt`.
- `neardup.py <out>`: label flips on near-identical pairs. Output: `neardup.txt`.
- `compile_teachers.py <pr-checkout> <data-dir> <out>`: 48 compiles with four teachers: dataset labels, Gemini, consistent, and random. Uses the same `compile_step` call as `benchmarks/gemini_benchmark.py`. Outputs: `compile-all.json`, `compile-table.txt`.
- `live_banking.py <pr-checkout> <data-dir> <out> <free-confirmation.json>`: the live check. It needs `GEMINI_API_KEY` and `STEPDOWN_MAX_USD=0`, and refuses any key whose fingerprint doesn't match the confirmed Free Tier project. It stops on a billing response, a 429 without a FreeTier quota ID, or the daily quota. It caches every response.
- `live_partial.py`: rebuilds the partial live run from the response cache, read only. Output: `live-partial-report.json`.
