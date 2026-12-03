"""Machine identity and effective CPU/provider settings for one-machine studies."""

import hashlib
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path


def machine():
    cpu = platform.processor() or platform.machine()
    if platform.system() == "Darwin":
        probe = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True
        )
        if probe.returncode == 0:
            cpu = probe.stdout.strip()
    elif Path("/proc/cpuinfo").exists():
        cpu = next(
            (
                line.split(":", 1)[1].strip()
                for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")
            ),
            cpu,
        )
    gpu = "not detected"
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        gpu = "Apple integrated GPU (ONNX CPU provider; GPU unused)"
    elif shutil.which("nvidia-smi"):
        probe = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if probe.returncode == 0:
            gpu = probe.stdout.strip()
    info = dict(
        hostname=platform.node(),
        system=platform.system(),
        platform=platform.platform(),
        architecture=platform.machine(),
        cpu=cpu,
        logical_cpus=os.cpu_count(),
        gpu=gpu,
    )
    identity = hashlib.sha256(json.dumps(info, sort_keys=True).encode()).hexdigest()[:16]
    info["machine_id"] = identity
    info["python"] = platform.python_version()
    info["threads"] = {
        key: os.getenv(key, "unset")
        for key in (
            "OMP_NUM_THREADS",
            "OPENBLAS_NUM_THREADS",
            "MKL_NUM_THREADS",
            "STEPDOWN_ONNX_THREADS",
            "LOKY_MAX_CPU_COUNT",
        )
    }
    try:
        import onnxruntime as ort

        info["onnxruntime_version"] = ort.__version__
        info["available_onnx_providers"] = ort.get_available_providers()
    except ImportError:
        info["onnxruntime_version"] = None
        info["available_onnx_providers"] = []
    return info


def row_fields(info, providers):
    return dict(
        machine_id=info["machine_id"],
        machine=info["hostname"],
        cpu=info["cpu"],
        gpu=info["gpu"],
        onnxruntime_provider=";".join(providers) or "not-used",
    )
