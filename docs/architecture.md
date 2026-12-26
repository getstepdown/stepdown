# Architecture and artifact flow

```text
one teacher/prompt's request logs
    | input redaction + versioned normalization
    v
random request split (seed + log order)
    | training: exact/rules + lexical/optional frozen BGE model
    | independent novelty reference
    | independent certification: fixed-sequence risk tests
    v
CompiledStep + report + portable artifact
    |
request -> exact/rules if certified and enabled
    |      else model + familiarity/confidence gate
    |      else original teacher (or Abstain without a fallback)
    v
answer + tier/confidence/novelty/reason/latency
    |
random shadow check -> per-route and per-label breach monitor -> disable + callback
```

Repeated input strings may occur in separate request-level splits; calibration
preserves their traffic frequency. This differs from the old distinct-input
certificate. Official benchmark test overlap is removed separately using the
same core normalizer. Retries/sessions may be correlated and need a suitable
sampling design before treating a request certificate as valid.

Code and model tiers have calibrated routing partitions. If monitoring disables
the code tier, that partition falls back; it is not silently handed to a model
certified on a different partition. A fallback teacher call does not imply an
input is wrong or malicious; it means the compiled route declined it.

The artifact contains `manifest.json`, generated `rules.py`, `model.json`,
`model.npz`, `novelty.npz` and `REPORT.md`. A certified embedding model adds
`embedding/model.onnx`, `embedding/tokenizer.json` and its license text.
The manifest records hashes and compatibility data. It does not prove who made the
artifact; an optional [signature](reference.md#api) does. Logs, cached teacher labels and original downloaded data are
separate local files. See [artifact](artifact.md) and [security](security.md).
