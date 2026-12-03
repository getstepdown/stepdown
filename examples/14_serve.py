"""Prepare a synthetic artifact for the curl/Node sidecar recipes.
Cost: $0, fake local teacher. Runtime: normally <60s.
Then: PYTHONPATH=examples stepdown serve data/examples/sidecar \
    --fallback-entrypoint _bootstrap:fake_teacher --fallback-timeout 2
"""

import argparse
from pathlib import Path

from _bootstrap import fake_teacher, pairs, sd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/examples/sidecar"))
    args = parser.parse_args()
    compiled = sd.compile_step(
        name="sidecar",
        records=pairs(3000),
        fallback=fake_teacher,
        target_error=0.02,
        shadow_rate=0,
        seed=0,
    )
    compiled.save(args.out)
    print(f"Saved synthetic sidecar artifact: {args.out}. API $0.")


if __name__ == "__main__":
    main()
