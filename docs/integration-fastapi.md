# A local FastAPI service

Install `examples/integration-requirements.txt`, then run
`python examples/11_fastapi.py`. Its offline
[TestClient](https://fastapi.tiangolo.com/tutorial/testing/) checks a successful
route and rejects empty input, without a socket or remote teacher. The app factory
accepts a compiled component and adds `POST /route` with a bounded text field.

The demo fallback is synthetic; shadow checks use that same teacher and the
compiled monitor. Route logs include tier, elapsed time and shadow status, and
the disable callback emits tier/observation metadata. No request text is logged
by this HTTP wrapper; an application attaching a persistent Step store must still
choose a redaction policy. Response JSON exposes route diagnostics and the label.

To inspect it manually, install uvicorn separately and use the localhost command
in the example header. This is an integration recipe, separate from the
`stepdown serve` sidecar. Monitor confidence state is per process; adding workers
does not create shared statistical history. Use `compiled.persist_monitor(database)` to share monitor history through SQLite;
measure throughput with your workload before adding workers.
