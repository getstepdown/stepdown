# Model and competitor provenance — free local use only

Checked 2026-11-24. No weights or third-party examples are committed.

## BGE-small-en-v1.5

[BAAI repository](https://huggingface.co/BAAI/bge-small-en-v1.5/tree/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a),
revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`.
The repository's LICENSE is MIT, copyright 2022 staoxiao; commercial use is
permitted with the notice and warranty disclaimer preserved. The local encoder
uses CLS pooling, L2 normalization and truncation to 256 tokens, as implemented
by the merged core. These choices differ from encoders with other pooling rules.

| File | SHA-256 |
|---|---|
| onnx/model.onnx (saved locally as model.onnx) | `828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35` |
| tokenizer.json | `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66` |
| LICENSE | `587a673933425dbc36ec61268d3b954051b2d3ef3c9b322ede357976055ffdd5` |

The runner records actual encoder byte hashes. Use only this pin for the
round-two comparison. `STEPDOWN_EMBEDDING_MODEL` points to verified local files;
inference never downloads weights.

## Qwen3-1.7B-4bit

Apache-2.0, exact model revision and every byte hash in
[local_model.json](teachers/local_model.json). See [local guide](LOCAL_TEACHER.md).
Its old 200-log pilot cannot assess Stepdown's power and the teacher's 35% quality
is unsuitable for headline evidence. A stronger teacher must pass a quality gate.

## TRACER

[`tracer-llm==0.3.3`](https://pypi.org/project/tracer-llm/0.3.3/),
[official source and README](https://github.com/adrida/tracer),
[MIT license](https://github.com/adrida/tracer/blob/main/LICENSE), copyright 2025
TRACER Contributors. Installed in an isolated Python 3.12 environment; dependencies
are recorded in each comparison run. Read the documented `fit`, `FitConfig`,
`load_router` and `predict` APIs before using them. No hosted endpoint is used.
The current project claims formal parity guarantees; evaluate the pinned version's
claim rather than repeat an older description as universally true.

## BARGAIN / DocETL

[DocETL MIT license](https://github.com/ucbepic/docetl/blob/main/LICENSE), copyright
2024 Shreya Shankar. [BARGAIN source](https://github.com/ucbepic/BARGAIN) and
[DocETL adapters](https://ucbepic.github.io/docetl/optimization/cascades/) reviewed.
The documented adapters operate on binary filter, resolve and equijoin decisions,
with accuracy/precision/recall targets. They are not a directly interchangeable
multiclass conditional-disagreement classifier. The BARGAIN 0.1.3 README additionally supports generic custom Proxy/Oracle
functions (MIT, copyright 2025 Sepanta Zeighami). Our offline runner uses that
API on cached labels, with its total-accuracy objective identified separately
from conditional cheap-path disagreement. No paid provider is called.

## Qwen3-8B-4bit (round two)

[MLX model](https://huggingface.co/mlx-community/Qwen3-8B-4bit/tree/545dc4251c05440727734bcd94334791f6ab0192),
revision `545dc4251c05440727734bcd94334791f6ab0192`, derived from
[Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B).
Apache-2.0 [license](https://huggingface.co/Qwen/Qwen3-8B/blob/main/LICENSE)
read in full. Attribution/notices and patent provisions apply; model weights are
not redistributed here. File sizes, immutable URLs and SHA-256 are pinned in
[qwen8b_model.json](teachers/qwen8b_model.json). Large-file SHA-256 comes from
Hub LFS metadata; small-file Git blob IDs were checked before pinning their SHA.
Local preparation verifies all downloaded bytes. Tested runtime remains
mlx-lm 0.32.2 on Apple Silicon; quality is not presumed from parameter count.

## Optional integration recipe dependencies (installed licenses read)

- fastapi==0.165.0: MIT; installed license SHA-256 `4ec89ffc81485b97fec584b2d4a961032eeffe834453894fd9c1274906cc744e`.
- httpx==0.28.1: BSD-3-Clause; installed license SHA-256 `4ec59d544f12b5f539a3a716fd321ac58ccd8030b465221f2c880200cdf28d8d`.
- langchain-core==1.8.4: MIT; installed license SHA-256 `4ec67e4ca6e6721dba849b2ca82261597c86a61ee214bbf21416006b7b2d0478`.

MIT notices and BSD notice/non-endorsement conditions apply. These remain
example-only dependencies, not Stepdown runtime requirements.
