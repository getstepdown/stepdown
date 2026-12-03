"""Use a compiled label step as a LangChain RunnableLambda.
Cost: $0, fake teacher, tracing disabled. Runtime: typically <10 seconds.
Optional dependencies live in examples/integration-requirements.txt.
"""

import os

from _bootstrap import fake_teacher, pairs, sd


def main():
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_TRACING"] = "false"
    try:
        from langchain_core.runnables import RunnableLambda
    except ImportError:
        raise SystemExit("Install examples/integration-requirements.txt") from None
    compiled = sd.compile_step(
        records=pairs(),
        name="langchain",
        fallback=fake_teacher,
        target_error=0.02,
        shadow_rate=0,
        seed=0,
    )
    chain = RunnableLambda(compiled)
    assert chain.invoke("refund ticket please") == "refund"
    assert chain.batch(["shipping ticket status", "bug ticket report"]) == ["shipping", "bug"]
    print("LangChain runnable passes invoke/batch, fake teacher, tracing off, API $0.")


if __name__ == "__main__":
    main()
