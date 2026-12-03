# FAQ

## Why not just fine-tune?

Fine-tuning can be the better choice when you need the smaller model to handle
the whole task, can retrain it and have an evaluation process. Stepdown's proposed
scope is narrower: use a cheap answer only when a calibrated gate permits it,
and preserve the existing teacher as fallback. Compare both on your own traffic;
there is no demonstrated universal savings advantage here.

## Why not a router?

A cheap/expensive model router may be simpler if you already operate several
models. Stepdown aims to include generated local code and a small CPU classifier,
with a measured conditional disagreement budget and a portable folder. Routing
quality and the validity of any risk claim must still be measured. A fallback
alone is not a guarantee.

## How does this compare with TensorZero, DSPy and OpenPipe?

They solve overlapping problems and can be useful alongside this project.
[TensorZero](https://github.com/tensorzero/tensorzero) provides infrastructure for
LLM applications including gateway, observability, evaluation and optimization.
[DSPy](https://dspy.ai/) programs and optimizes LM pipelines, including prompt and
fine-tuning optimizers. [OpenPipe](https://github.com/OpenPipe/OpenPipe) provides
LLM data collection/fine-tuning tooling. Stepdown is proposing a smaller target:
a fixed-label call compiled into local tiers with abstention and a documented
risk budget. It is not a replacement for their broader toolchains. These links
identify primary project sources; features change, and no head-to-head result
has been measured here. Do not claim competitors cannot implement calibration.

## Is a confidence of 0.99 a guarantee?

No. Class probabilities may be miscalibrated, especially for unfamiliar inputs.
The risk procedure needs held-out calibration and valid threshold selection.
The novelty gate is another filter, not an oracle for unseen intent classes.

## Does 1% disagreement mean 1% less accuracy?

It means the intended maximum **conditional cheap-path disagreement with the
teacher**, under the stated assumptions. Teacher accuracy and ground-truth
accuracy are different. Overall disagreement also depends on coverage.

## What if I have too little data?

Expect low coverage, disabled tiers or `NotEnoughData`. A source file sorted by
class is especially dangerous if you take its first rows. Randomize representative logs. The current core splits independent request
positions and preserves duplicate frequency; correlated sessions need separate treatment. Do not loosen the statistical
procedure merely to obtain a more appealing number.

## Does it work offline?

Cheap tiers are intended to run locally. A remote teacher still requires network
access when a route abstains or is shadowed. A fully offline deployment needs a
local fallback or an explicit abstention policy. The examples' fake teacher is
local; its success does not imply a real remote fallback works offline.

## Why not TRACER?

[TRACER](https://github.com/adrida/tracer) also learns a local surrogate from LLM
traces and falls back when its gate declines. Its published Banking77 study
reports 83.2% coverage with 95.9% teacher agreement; those are the authors' numbers,
with a different teacher and setup, not a matched comparison with Stepdown.
TRACER offers broader surrogate selection and adaptive refitting. Its current
README also claims parity guarantees, so describing all versions as simply
"no guarantee" would be unfair; the statistical claim and software version need
to be compared explicitly. Round-two evaluation will measure both on identical
outer splits and cached labels before claiming a coverage advantage.

## Why not BARGAIN?

[BARGAIN in DocETL](https://ucbepic.github.io/docetl/optimization/cascades/)
certifies model cascades and is relevant prior art for statistical risk control.
The documented adapters support binary filter and matching operators and target
accuracy, precision or recall; these differ from multiclass conditional cheap-path
disagreement. DocETL can be a better fit for an existing document-processing
pipeline. We have no matched BARGAIN result and claim no performance advantage.

## Why not just cache?

An exact cache is simpler and ideal when identical requests dominate. Stepdown's
certified exact tier retains repeated-request frequency, while a local model may
also answer new wording. A cache with inconsistent or stale teacher labels still
needs a policy for correctness and drift. Our semantic-cache baseline uses a
fixed TF-IDF similarity threshold; it is not evidence against every embedding cache.
