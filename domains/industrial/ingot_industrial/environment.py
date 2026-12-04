"""Record a conservative numerical environment identity, not an attestation."""
import os
import platform
import sys

import numpy as np


def fingerprint() -> dict:
    return {
        "schema": "industrial-environment/1",
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "numpy": np.__version__,
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "byteorder": sys.byteorder,
        "numpy_build": np.__config__.show(mode="dicts"),
        "thread_settings": {name: os.environ.get(name) for name in (
            "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
            "BLIS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")},
    }
