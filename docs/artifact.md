# Compiled artifact contract

The v0.1 folder contains `manifest.json`, `rules.py`, `model.joblib`, `novelty.npz`
and `REPORT.md`. The merged core verifies hashes and format compatibility when
loading. Examples use artifacts they just created in temporary directories.

The manifest records the format/library/normalization versions, step name,
creation time, logged-data hash, split seed, error/confidence budgets, thresholds,
label set, per-tier counts and bounds, Python/sklearn versions and file hashes.
The report explains coverage, calibration, warnings and disabled tiers. See the saved manifest and report for the exact fields in your artifact version.

```python
compiled.save("build/ticket-intent")
restored = sd.load("build/ticket-intent", fallback=teacher)
```

Only load artifacts from trusted producers. Joblib uses pickle semantics and can
execute code. A valid checksum proves consistency with a manifest, not the
producer's identity or the safety of its code. Generated `rules.py` is executable
Python as well. Review and authenticate artifacts through your release process.

Compare readable rules, manifest and report during review; binary models are not
meaningfully diffable. Keep the original artifact and its dependency environment
for rollback. An incompatible format should raise `sd.ArtifactVersionError`.
Changing fallback behavior or silently mixing teacher versions invalidates a
simple agreement comparison. Never commit artifacts derived from sensitive logs
without checking that exact-match tables and rules do not expose the input text.
