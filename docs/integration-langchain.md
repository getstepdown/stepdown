# A LangChain runnable

Install `examples/integration-requirements.txt` in your example environment, then
run `python examples/10_langchain.py`. A
[RunnableLambda](https://reference.langchain.com/python/langchain-core/runnables/base/RunnableLambda)
wraps the compiled step's callable interface and supports invoke and batch. The
batch in this recipe is LangChain's wrapper. For Stepdown's own vectorized batching,
call [`route_batch`](integration-batch.md).
No new core dependency is introduced.

The example uses a fake teacher and disables LangChain/LangSmith tracing before
import, so requests stay local. The same compiled component can sit inside an
existing chain wherever it expects a text-to-label callable. Preserve the same
preprocessing and label vocabulary. JSON objects with enum or boolean fields
work through [`output_schema`](integration-structured.md); free-form text does not.
