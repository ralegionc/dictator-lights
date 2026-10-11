"""Run pipeline steps in order: python run.py [step ...]

Works under `python -I` (isolated mode), which leaves the project folder off sys.path.
"""
import runpy
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = ["fetch", "zonal", "panel", "replicate", "robustness", "countries", "figures", "report"]

if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    args = sys.argv[1:] or STEPS
    for step in args:
        name, *rest = step.split(":")
        t = time.time()
        print(f"\n######## {name} {' '.join(rest)}", flush=True)
        sys.argv = [str(ROOT / f"{name}.py"), *rest]
        runpy.run_path(str(ROOT / f"{name}.py"), run_name="__main__")
        print(f"######## {name} done in {time.time() - t:.0f}s", flush=True)
