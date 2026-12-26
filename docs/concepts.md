# Concepts

A **teacher** is the function already producing labels. A **Step** records its
inputs and outputs. A **compiled step** tries cheaper answers and calls the same
teacher when it abstains. The compiled folder belongs in your deployment, not on
a Stepdown server.

Stepdown has three local routes: an exact table of normalized inputs, mined phrase
rules, and a logistic-regression classifier on TF-IDF features with optional local
BGE embeddings. If your log has [label probabilities](probabilities.md), the
classifier trains on them. Rules and model confidence alone are not
permission to answer. Calibration determines which tiers can be enabled and
which gates pass. A failed tier should be disabled and visible in the report.

The model gate combines probability, a novelty score relative to training inputs,
and minimum label support. Unfamiliar inputs should fall back even if the model
is confident. A conformal novelty p-value is a ranking of unfamiliarity, not the
probability a label is correct. Unseen classes can still resemble familiar ones;
the gate does not guarantee perfect detection.

**Coverage** is the fraction answered locally. **Cheap-path disagreement** is the
fraction of those local answers that differ from the teacher. If coverage is
zero, this conditional error is undefined. Overall added disagreement is a
different quantity: coverage times conditional disagreement when fallback exactly
matches the reference teacher. Ground-truth accuracy can improve or worsen
independently, because the teacher can be wrong too.

Example (arithmetic only, not a result): coverage `c`, shadow probability `s`,
constant teacher cost `T` and local cost `L` give per-request deployment cost
`(1-c)T + csT + cL`. Savings relative to teacher-only are `c(1-s-L/T)`.
Compile cost and teacher labeling cost are separate one-time expenses; include
their amortization when deciding whether this is useful for your traffic.
