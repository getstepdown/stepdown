"""Lift Darwin background policy once at 03:30 local time, without polling."""

import argparse
import datetime as dt
import os
import subprocess
import time
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent", type=int, required=True)
    p.add_argument("--status-file", type=Path, required=True)
    a = p.parse_args()
    deadline = dt.datetime.now().replace(hour=3, minute=30, second=0, microsecond=0)
    delay = max(0, (deadline - dt.datetime.now()).total_seconds())
    with a.status_file.open("a") as h:
        h.write(
            f"Policy timer: background until {deadline.isoformat()}; thread counts stay fixed.\n"
        )
    time.sleep(delay)
    pairs = subprocess.check_output(["ps", "-axo", "pid=,ppid="], text=True)
    descendants = {a.parent}
    pairs = [tuple(map(int, line.split())) for line in pairs.splitlines() if line.strip()]
    changed = True
    while changed:
        previous = len(descendants)
        descendants.update(pid for pid, parent in pairs if parent in descendants)
        changed = len(descendants) != previous
    failures = []
    # Parent first; new children now inherit normal policy.
    for pid in [a.parent, *sorted(descendants - {a.parent})]:
        result = subprocess.run(
            ["/usr/sbin/taskpolicy", "-B", "-p", str(pid)], capture_output=True, text=True
        )
        if result.returncode:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                continue
            failures.append(dict(pid=pid, error=result.stderr.strip()))
    with a.status_file.open("a") as h:
        h.write(
            f"{dt.datetime.now().isoformat()} Policy: removed background with taskpolicy -B "
            f"for process tree; errors={failures}. Threads unchanged.\n"
        )


if __name__ == "__main__":
    main()
