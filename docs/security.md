# Security and data handling

Step logs stay local by design. They can contain personal data, credentials or
customer text; protect them like production data. The public `Step` contract
accepts `redact=callable`. Review the core's exact redaction order before relying
on it; input sent to your teacher and input saved to disk are different surfaces.
A redaction transform can also remove predictive information, so evaluate the
same representation you intend to deploy.

Keep API keys in environment variables only. Do not put them in examples, shell
history, logs, notebooks or committed files. The teacher adapter never prints
keys or full provider exception bodies. Its cached responses, batch journals and
raw evaluation inputs are private local files, not safe public deliverables.
The only Stepdown command that uses the network is
`stepdown download-model`, which fetches the pinned embedding model and sends
nothing from your logs. Offline examples require no credentials. Example 02 uses your own Anthropic key
and makes billable requests; review its cost note before running it. Other SDK
integration examples use mocked clients.

Artifacts store the model as JSON and numeric arrays, and the loader reads the
generated `rules.py` as data without running it. The exception is format 1, from
before 0.1.0: its Joblib payload can execute code, so loading it needs an explicit
`legacy_joblib=True` and a producer you trust. Checksums detect changed bytes, but an
attacker can replace the manifest too. When an artifact crosses a trust boundary,
sign it with `stepdown sign` and load it with `verify_key` and
`require_signature=True`.

Before staging files, inspect `git status` and staged names. The root ignore file protects data, builds, environment files and Python caches.
`results/.gitignore` protects `results/raw/` in fresh clones. Do not
force-add ignored content. Commit only aggregate tables/plots after checking
that labels, filenames and report text do not themselves reveal private data.

This document describes expected practices and known gaps, not a security audit.
For vulnerability reporting, see [SECURITY.md](https://github.com/getstepdown/stepdown/blob/main/SECURITY.md).

Artifacts can contain normalized training text in exact-match tables and per-input
feature vectors/vocabulary in novelty and model files. Treat artifacts as sensitive
as the logs. Redact
before recording/compiling. The redaction hook handles input text, not every
possible metadata/output field.
