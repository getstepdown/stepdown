# Batch CSV classification

`examples/12_batch_csv.py` uses `CompiledStep.route_batch`, preserves input order
and writes an output CSV with label and tier. It creates its own temporary CSV
and uses a fake teacher at $0.
This is the core batch API, unlike the LangChain wrapper's generic `.batch`.
Batch throughput and thread safety need the core's own tests and measured
production workload; this small ordered-output example makes no speedup claim.
