"""A real shell probe ensures a crashed stage cannot strand the overnight queue."""

import os
import subprocess
from pathlib import Path


def test_shell_retries_and_continues_after_exhausted_stage(tmp_path):
    root = Path(__file__).resolve().parents[2]
    stub = tmp_path / "python"
    stub.write_text(
        "#!/bin/bash\n"
        "if [ \"$1\" = '-m' ] && [ \"$2\" = 'benchmarks.round2_pipeline' ]; then\n"
        "  stage=$4\n"
        "  printf '%s\\n' \"$*\" >> '" + str(tmp_path / "calls") + "'\n"
        '  printf \'%s %s %s\\n\' "$stage" "$OMP_NUM_THREADS" "$STEPDOWN_ONNX_THREADS" >> \''
        + str(tmp_path / "thread-calls")
        + "'\n"
        '  if [ "$stage" = a ]; then exit 2; fi\n'
        "fi\nexit 0\n"
    )
    stub.chmod(0o700)
    state = tmp_path / "state"
    result = subprocess.run(
        [
            "bash",
            str(root / "benchmarks/overnight.sh"),
            str(root),
            str(stub),
            str(stub),
            "unused-encoder",
            "unused-validation",
            str(state),
            str(tmp_path / "results"),
        ],
        env=dict(
            os.environ, STEPDOWN_B_THREADS="15", STEPDOWN_C_THREADS="15", STEPDOWN_STAGES="a b c"
        ),
        timeout=10,
    )
    assert result.returncode == 1
    calls = (tmp_path / "calls").read_text().splitlines()
    assert len(calls) == 6
    assert sum("--stage a --resume" in call for call in calls) == 4
    assert "--stage b --resume" in calls[-2]
    assert "--stage c --resume" in calls[-1]
    assert "exhausted three retries" in (state / "STATUS.txt").read_text()
    assert not (state / "overnight.lock").exists()
    assert "stage c: full threads=15" in (state / "STATUS.txt").read_text()
    assert (tmp_path / "thread-calls").read_text().splitlines() == [
        "a 2 2",
        "a 2 2",
        "a 2 2",
        "a 2 2",
        "b 15 15",
        "c 15 15",
    ]
