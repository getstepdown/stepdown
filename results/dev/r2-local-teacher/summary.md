# Local 8B teacher quality — development only

**FAIL: 602/1,000 correct (60.2%), below the predeclared 80% gate.**
Descriptive exact 95% accuracy interval: 57.09%–63.25%.
No full Stepdown or 10k+ labeling run was started with this teacher.

Teacher: `mlx-community/Qwen3-8B-4bit@545dc4251c05440727734bcd94334791f6ab0192`,
Apache-2.0, local MLX, API spend **$0**. The fixed 1,000-example Banking77 test
sample uses seed 904; no prompt/model tuning was performed on these labels.
The same constrained greedy enum decoder used in the prior adapter is measured,
not unconstrained model chat. This may limit teacher quality and is part of the
configuration being evaluated. It is not a Stepdown coverage result.

Twenty independent greedy repeat pairs have disagreement 0.0%; this is
reproducibility, not a measure of stochastic teacher noise. Hardware, weight
hashes, prompt, exact revision and runtime versions are in the
[aggregate provenance](banking77-quality.json). No test sentences, per-example
predictions, weights or caches are committed. Electricity/hardware/time are
excluded from API dollars. The GPU was available through native Metal access.

The requested >=80%-accurate teacher was not achieved with this configuration.
This does not prove every local model or decoding method is infeasible on the
laptop. In accordance with the stop rule, full labeling is not queued and test
results will not be used to search prompts.
