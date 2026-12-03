"""Offline synthetic compatibility check; never a comparison result."""

import json
import tempfile
from pathlib import Path

import numpy as np
import tracer
from BARGAIN import BARGAIN_A, Oracle, Proxy


def main():
    rng = np.random.default_rng(42)
    y = np.arange(1200) % 3
    x = np.eye(3)[y] + rng.normal(0, 0.01, (1200, 3))
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root / "traces.jsonl"
        source.write_text(
            "".join(
                json.dumps(dict(input=f"synthetic {i}", teacher=str(label))) + "\n"
                for i, label in enumerate(y)
            )
        )
        tracer.fit(
            source,
            artifact_dir=root / "artifact",
            embeddings=x,
            config=tracer.FitConfig(target_teacher_agreement=0.97, verbose=False),
        )
        router = tracer.load_router(root / "artifact")
        r = router.predict(x[0])
        assert r["decision"] in {"handled", "deferred"}

        class P(Proxy):
            def proxy_func(self, text):
                return text, 1.0

        class SyntheticOracle(Oracle):
            def oracle_func(self, text, pred):
                return pred == text, text

        records = list(map(str, range(300)))
        out, used = BARGAIN_A(
            P(verbose=False, max_workers=1),
            SyntheticOracle(verbose=False, max_workers=1),
            target=0.97,
            delta=0.05,
            verbose=False,
            seed=0,
        ).process(records, return_oracle_usage=True)
        assert out == records and len(used) == len(records)
    print("TRACER and BARGAIN documented offline APIs pass synthetic compatibility check.")


if __name__ == "__main__":
    main()
