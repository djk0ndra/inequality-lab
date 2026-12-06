"""Measure repeatable diagnostics with different ownership densities on the same host."""

import json
import resource
import subprocess
import sys
from statistics import median
from time import perf_counter

from inequality_lab.config import Scenario
from inequality_lab.research import run_research


def worker(mode, n, f, months):
    ownership = ({"family": "pareto", "owner_fraction": .25, "min_owners": 30, "max_owners": 120}
                 if mode == "sparse" else {"family": "equal"})
    setup = Scenario(households=n, firms=f, months=months, ownership=ownership,
                     population={"target_gini": None, "cash_gini_target": .45})
    start = perf_counter()
    result = run_research(setup)
    seconds = perf_counter() - start
    if result["status"] != "completed":
        raise RuntimeError(result["failure"])
    maxrss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(seconds=seconds, rss_mib=maxrss / (1024**2 if sys.platform == "darwin" else 1024),
                months=len(result["periods"]) - 1, nonzero_ownership=int(sum(result["snapshots"][0]["firms"]["owner_count"])))


def main():
    if len(sys.argv) > 1:
        print(json.dumps(worker(sys.argv[1], *map(int, sys.argv[2:]))))
        return
    for mode, n, f, months in (("equal", 1000, 10, 36), ("sparse", 1000, 10, 36), ("sparse", 10000, 100, 36)):
        rows = [json.loads(subprocess.run([sys.executable, __file__, mode, str(n), str(f), str(months)],
                                         check=True, text=True, capture_output=True).stdout) for _ in range(3)]
        print(json.dumps(dict(mode=mode, households=n, firms=f, months=months,
                              median_seconds=median(x["seconds"] for x in rows),
                              max_rss_mib=max(x["rss_mib"] for x in rows), trials=rows)))


if __name__ == "__main__":
    main()
