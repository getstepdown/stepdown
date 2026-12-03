# Round 3 research: can a better "is this input familiar?" signal win back products coverage?

**Summary (2026-11-25 overnight, review; no API spend, local CPU, dataset labels as teacher, no `src/` changes)**
1. **No:** under training-only calibration, no tested signal recovers the 79% → 48% coverage loss while keeping ≥95% fallback on every never-seen-category holdout. The practical ceiling is about 53%.
2. **Best trade-off:** model agreement plus a Gaussian density margin in embedding space (`agree+density_margin`, 2% allowance): **53.4%** coverage vs #44's 47.2%, 7× fewer wrong local answers (0.04% vs 0.27%), and 18/20 vs 17/20 holdouts passing. But the worst case is far worse: **69%** fallback vs 92% when a near-duplicate sibling category is missing.
3. **New finding: shipped #44 misses ≥95% on 3 of 20 holdouts at ε=1% and 5 of 20 at ε=3%** (worst 87.7%), all involving Fridge Freezers. #44's own three test seeds happened to pass. I verified this with the real `compile_step`. PR #47's README wording is corrected to match.
4. **Root cause:** training-only simulation can't anticipate a missing sibling family. When "Fridge Freezers" and "Fridges" are both absent, their items look like ordinary "Freezers" on every input-only signal. At ε=3%, the model tier leaks another 45–57 such items.
5. **Recommendation for core:** keep #44's gate as the default. Ship `agree+density_margin` only as an opt-in with the risk stated. Spend round 3 on (a) the ε=3% model-tier leak and (b) a per-label shadow monitor that catches the missing-sibling case live.

## Question and protocol
#44 gates phrase rules with three checks:
- model agreement with the rule's label;
- blended confidence ≥ a training-selected cutoff;
- a class-normalized kNN novelty floor.

On uci_products that cut ordinary-traffic coverage from ~79% to ~48% (`reviews/pr-44.md` §4). The question: can a better familiarity signal recover coverage while keeping ≥95% fallback on never-seen categories?

**Pipeline (`reviews/sim/products-familiarity/run.py`)** uses Stepdown's own components unchanged: exact table, mined phrase rules, TF-IDF+BGE `LocalModel`, `NoveltyGate` and Clopper–Pearson.
- **Data split:** `fit / cert = split_records(train, 0.3, seed)`, the same 70/30 split as `compile_step`.
- **Train-only thresholds:** every signal's threshold τ is chosen on `fit` only, by 5 class-holdout folds (every 5th label held out). It's the most permissive τ for which gated rules answer ≤ A of simulated-unknown inputs pooled, and ≤ A + 2 points in every fold, with A ∈ {2, 3, 4}%. No test row and no certification label is used to choose anything.
- **Certification:** the code tier (exact + gated rules) on `cert` with Clopper–Pearson at δ/3, which is `compile_step`'s code-test share. Every configuration below certified.
- **Ordinary traffic:** coverage and error on the full official test split, seeds 0–2.
- **Never-seen categories:** fallback = share of held-out-category test inputs not answered locally. I used **20 holdouts** (seeds 0–19 of `unseen_partition`) instead of 3, because seeds 0–2 contain only one hard pair.
- **Validation of the framework:** its re-implementation of #44 (`s44`) equals the real #44 `compile_step` on **all 20 holdouts to 4 decimals at ε=1%**. On ordinary traffic, seed 0 gives the same 48.09%, 8 wrong, and the same thresholds.
- **Scope:** only the code tier is modelled. Products' model tier doesn't certify at ε=1%. At ε=3% it certifies on some holdouts, so real 3% fallback is lower than the code-only numbers (see #44's real 3% row). The rule gate is ε-independent, so the code-only rows are identical at 1% and 3%.

**Signals tested** (higher = more familiar):

| Signal | What it measures |
|---|---|
| `knn_global_p` | conformal p of mean 3-NN cosine distance to *any* training input (BGE) |
| `knn_label_p` | the same, within the rule's label (the core of #44's check, without confidence/agreement) |
| `rule_conformal_p` | p-value against training inputs decided by **the same rule** (falls back to label-level below 20 matches) |
| `density_p` | p-value of Mahalanobis distance to the rule label's Gaussian (PCA-64 of BGE, shared covariance) |
| `density_margin` | (distance to the nearest *other* label's Gaussian) − (distance to the rule label's Gaussian) |
| `agree_minprob` | min(TF-IDF head P(label), BGE head P(label)) |
| `lex_overlap`, `lex_alpha` | share of input tokens seen in the label's training inputs (all tokens / tokens without digits) |
| `agree+X` | X, but only if the TF-IDF and BGE heads **both** predict the rule's label |
| `conf99+X` | X, but only if the blended model confidence is ≥ 0.99 for the rule's label |
| `min(...)` | rank combination: minimum of each signal's quantile among known-class rule hits in the training folds |
| `fix44` | #44's gate at its loosest fixed setting (confidence 0.9, class-normalized novelty p ≥ 0.375) |
| `s44&X`, `fix44&X` | AND of that gate and X's own training-calibrated threshold |

## Results (uci_products, dev only, dataset labels as teacher)
Ordinary coverage is the mean over seeds 0–2 on the official test split; error is wrong local answers / local answers over those runs. Fallback is over the 20 held-out-category holdouts. The `none` row is pre-#44.

| Signal | Allowance | Ordinary coverage | Error on local answers | Holdouts ≥95% (of 20) | Worst holdout | Mean fallback |
|---|---:|---:|---:|---:|---:|---:|
| none (rules ungated, pre-#44) | — | 78.9% | 0.57% | 6 | 50.5% | 81.5% |
| **#44 (`s44`, code tier)** | — | **47.2%** | 0.27% | **17** | **91.7%** | 98.1% |
| *#44 real `compile_step`, ε=1%* (code + model) | — | *46.9%* | — | *17* | *91.7%* | *98.1%* |
| *#44 real `compile_step`, ε=3%* (code + model) | — | *49.1%* | — | *15* | *87.7%* | *97.1%* |
| **agree+density_margin** | 2% | **53.4%** | **0.04%** | **18** | **69.2%** | 97.6% |
| density_margin | 2% | 53.4% | 0.04% | 18 | 69.5% | 97.3% |
| density_margin | 3% | 53.9% | 0.04% | 18 | 67.3% | 96.8% |
| conf99+density_margin | 2% | 53.3% | 0.04% | 18 | 70.3% | 97.8% |
| fix44 | — | 52.8% | 0.31% | 15 | 91.7% | 97.3% |
| fix44&density_margin | 2% | 35.0% | 0.02% | 19 | 92.4% | 99.3% |
| s44&density_margin | 2% | 31.7% | 0.02% | 19 | 92.4% | 99.3% |
| agree+lex_overlap | 3% | 58.3% | 0.14% | 17 | 66.0% | 96.2% |
| agree+min(lex,knn_label) | 4% | 62.6% | 0.19% | 14 | 66.0% | 95.2% |
| agree_minprob | 3% | 53.9% | 0.14% | 15 | 67.7% | 95.8% |
| rule_conformal_p | 3% | 48.7% | 0.29% | 14 | 65.5% | 93.1% |
| knn_label_p | 3% | 45.4% | 0.30% | 14 | 65.5% | 92.6% |
| knn_global_p | 3% | 42.3% | 0.46% | 14 | 63.2% | 91.3% |
| density_p | 3% | 13.1% | 0.12% | 14 | 64.9% | 92.7% |
| lex_alpha (any variant) | 2–4% | 0.0% (τ rejects all) | — | — | — | — |

The full grid (every signal × allowance × ε, per seed) is in `reviews/sim/products-familiarity/results_v*.json`. `final_table.txt` and `summarize.py` produce the tables.

**Where each gate fails** (holdouts below 97% fallback, ε=1%):

| Gate | Failing or marginal holdouts |
|---|---|
| #44 | seed 6 Fridge Freezers + Fridges 92.4% · seed 7 CPUs + Fridge Freezers 91.7% · seed 17 CPUs + Fridge Freezers 94.0% · seed 8 96.5% |
| fix44 | the same, plus seed 0 92.4%, seed 11 94.4%, and seeds 4/5/18 at 95.7–96.9% |
| agree+density_margin | seed 6 **69.2%** · seed 17 **86.1%** (everything else ≥98%) |

## What the numbers say
1. **The ordinary inputs #44 rejects look just as unfamiliar as genuinely new categories, on every signal tried.**
   - Coverage-raising signals (lexical overlap, model agreement, per-rule conformal p) buy 6–15 points only by also answering held-out-category inputs. Their training-only thresholds don't transfer: simulated unknowns in the folds are easier than real ones.
   - Above about 53–54% coverage, nothing keeps ≥17/20 holdouts.
2. **The density margin is the best available trade-off.**
   - At equal or better pass counts, it gains about 6 points over #44 and makes about 7× fewer wrong local answers on ordinary traffic.
   - Being a *relative* score (rule label vs nearest other label), it fails badly when the confusable neighbor class is missing. In seed 6, "Fridge Freezers" and "Fridges" are both held out, so "Freezers" has no close rival and the margin is large.
3. **#44's own guard isn't robust, and that's the more important finding.**
   - On every failing holdout, #44's training-selected rule gate fell to its loosest allowed setting (confidence 0.9, floor 0.375): the training-fold simulation saw no sibling structure, because the siblings aren't in the logs.
   - At ε=3% the model tier adds 45–57 more wrong local answers on those holdouts (seed 6: 120 from rules + 57 from the model).
   - This can't be fixed by better input statistics alone: training data with the whole sibling family missing contains no evidence that the family exists.
4. **AND-combinations restore robustness but give back the coverage** (19/20 holdouts at 32–35%). They're useful only if the guard matters more than coverage.

## Recommendation for core
1. **Keep #44's gate as the default.** No tested signal improves coverage *and* keeps #44's worst case (about 92%). A product built on "unfamiliar inputs go back to the LLM" shouldn't trade a 92% worst case for 69% to gain 6 points.
2. **Offer `agree+density_margin` as an opt-in** (`rule_familiarity="density"`), for teams whose categories are stable:
   - **Expected:** products ordinary coverage about **53%** (vs 47%), error about **0.04%** (vs 0.27%), 18/20 holdouts ≥95%.
   - **Risk, stated in the report:** if a close sibling category is missing from the logs, 14–31% of its traffic can be answered locally, wrongly, until the monitor trips.
   - **Implementation (training-only, stays valid Learn-then-Test):**
     - fit a PCA-64 basis on training BGE vectors, per-label means and a shared covariance with ridge 1e-3·tr/d;
     - margin = min over other labels of Mahalanobis distance, minus the rule label's;
     - require TF-IDF and BGE heads to agree with the rule;
     - choose τ with the existing class-holdout folds (pooled ≤2%, every fold ≤4%), fixed before the certification test;
     - store the basis, means, inverse covariance and τ in the artifact (a new format version).
3. **Priority fix, independent of coverage: the ε=3% model-tier leak.** On the failing holdouts the model tier answers 45–57 held-out-category inputs. Apply the rule-familiarity floor to model answers too, or (an untested idea) require `conf ≥ 0.99` for model answers whose label has a near-duplicate sibling, i.e. its nearest other-label mean falls within the 10th percentile of label-mean distances.
4. **For the missing-sibling case, use live evidence, not better statistics:** a per-label shadow monitor. Sample a fixed share of each rule label's local answers and disable that label's rules when its lower confidence bound exceeds ε. That's the existing monitor at label granularity.
5. **Don't chase the 79% back.** Most of the 31 points #44 gave up on ordinary products traffic can't be told apart from never-seen categories with these features. More coverage needs a stronger encoder, or teacher feedback on the gated inputs, not a better threshold.

## Reproduce
```sh
export STEPDOWN_DATA_DIR=<data dir with uci_products/source.zip> PYTHONPATH=src:.
python reviews/sim/products-familiarity/build_cache.py <bge-small dir> products-bge.npz   # ~6 min at 2 threads
python reviews/sim/products-familiarity/run.py --cache products-bge.npz --seeds 0,1,2 --scenarios iid --workers 3 --out iid.json
python reviews/sim/products-familiarity/run.py --cache products-bge.npz --seeds 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19 --scenarios unseen-class --workers 14 --out unseen.json
W=6 python reviews/sim/products-familiarity/verify_pr44_holdouts.py <bge-small dir> products-bge.npz pr44.json   # real compile_step
```
At full speed (15 threads): about 1 min for the ordinary runs, about 2.5 min for the 20 holdouts and about 6 min for the real-#44 verification. Results here: `results_v5_iid.json` and `results_v5_unseen.json` (final signal set), `results_v4*.json` (previous iteration, without `fix44`; v1–v3 superseded and not kept), and `verify_pr44_holdouts*.json` (real #44, 20 holdouts × both ε). The embedding cache is derived data and isn't committed.
