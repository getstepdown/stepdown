# Security

Report vulnerabilities privately through
[Stepdown's GitHub security advisories](https://github.com/getstepdown/stepdown/security/advisories/new).

Artifact formats 2 to 5 store model coefficients, vocabulary and feature weights as
JSON and numeric arrays. Stepdown reads generated rules as literal data.
Format 1 requires an explicit `legacy_joblib=True` opt-in. Its Joblib
reader can execute arbitrary code, so enable it only for a trusted producer.
Manifest checksums detect corruption. They cannot authenticate modified
coefficients or establish artifact provenance. Use a public key obtained
through a trusted channel and set `verify_key` or `STEPDOWN_VERIFY_KEY`.
An artifact containing a detached signature requires a verification key.
Set `require_signature=True` to reject unsigned artifacts as well.

The loader checks generated rules against the known standalone module shape
and verifies bundled encoder files against the pinned BGE digests before
initializing ONNX. Enable `allow_custom_encoder` only for a trusted bundle.
