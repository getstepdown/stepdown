# Choosing epsilon and delta

Pick epsilon from the consequence of a wrong **local answer**, before measuring
coverage. A low-risk tag may tolerate more disagreement than a payment, security
or compliance decision. If no added error is acceptable, finite calibration does
not prove zero population error; keep a teacher or human review policy. The
teacher itself may be wrong even when Stepdown agrees.

Delta is the calibration procedure's failure allowance over independent samples.
It is not the probability that a single prediction is wrong. Lower delta or
epsilon requires more accepted calibration requests and can reduce coverage.
With zero disagreements, one fixed test at 95% confidence needs 299 accepted
requests to bound 1% error; tier allocation and gate selection may need more.
This is arithmetic from the [bound](guarantee.md), not a benchmark observation.

## Hypothetical cost/risk example

Assume one million monthly calls, teacher price $0.002 per call, zero modeled
local cost and 2% shadow sampling. At 60% coverage, expected teacher calls avoided
are `1,000,000 * .60 * .98 = 588,000`; modeled savings are $1,176 from a $2,000
teacher-only bill. At epsilon 1%, the conditional allowance corresponds to at
most 6,000 disagreements among 600,000 local answers **if the population bound
holds**, before counting teacher errors. This is not a prediction of how many
mistakes will happen.

A different hypothetical deployment at 70% coverage and epsilon 3% avoids
686,000 teacher calls ($1,372), but permits up to 21,000 cheap-path disagreements.
The extra modeled $196 does not automatically justify the added risk. These
coverages are assumptions, not outputs from a dataset. Include input/output token
mix, fallback and shadow work, local compute and compile/labeling amortization in
a real decision. A local free teacher has zero API price, so dollar-savings
fractions are undefined; measure calls avoided and actual runtime instead.

Choose a budget, compile once using representative logs, and evaluate on an
independent future-like holdout. Do not repeatedly tune epsilon or other settings
against that holdout and then present it as untouched evidence. Show zero-coverage
runs and shift failures alongside favorable configurations.
