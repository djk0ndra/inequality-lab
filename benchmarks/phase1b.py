"""Measure research observation and local run persistence in fresh processes."""

import json
import resource
import subprocess
import sys
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from inequality_lab.config import Scenario
from inequality_lab.repository import load, save
from inequality_lab.research import run_research


def worker(people, firms, months):
    config = Scenario(households=people, firms=firms, months=months)
    start = perf_counter()
    result = run_research(config)
    computed = perf_counter()
    if result["status"] != "completed":
        raise RuntimeError(result["failure"])
    meta = save("runs", "Benchmark", result)
    saved = perf_counter()
    restored = load("runs", meta["id"])[1]
    loaded = perf_counter()
    assert restored["config_sha256"] == result["config_sha256"]
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "compute_s": computed - start, "save_s": saved - computed, "load_s": loaded - saved,
        "peak_rss_mib": rss / (1024**2 if sys.platform == "darwin" else 1024),
        "bytes": sum(p.stat().st_size for p in Path(sys.argv[-1]).rglob("*.gz")),
    }


def main():
    if len(sys.argv) > 1:
        print(json.dumps(worker(*map(int, sys.argv[1:4]))))
        return
    import os
    outcomes = {}
    for n, f, months in ((1000, 10, 36), (10000, 100, 36), (10000, 100, 360)):
        runs = []
        for _ in range(3 if months == 36 else 1):
            with TemporaryDirectory() as directory:
                output = subprocess.run([sys.executable, __file__, str(n), str(f), str(months), directory],
                                        check=True, capture_output=True, text=True,
                                        env=os.environ | {"INEQUALITY_LAB_DATA": directory})
                runs.append(json.loads(output.stdout))
        mids = {key: median(r[key] for r in runs) for key in ["compute_s", "save_s", "load_s", "bytes"]}
        mids["max_rss_mib"] = max(r["peak_rss_mib"] for r in runs)
        outcomes[f"{n}x{f}x{months}"] = {"summary": mids, "trials": runs}
    print(json.dumps(outcomes, indent=2))


if __name__ == "__main__":
    main()
