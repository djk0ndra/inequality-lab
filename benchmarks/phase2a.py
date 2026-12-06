"""Execute and time the predeclared Phase 2A factorial design."""

import argparse
import json
import resource
import sys
from pathlib import Path
from time import perf_counter

from inequality_lab.__main__ import provenance, write_new
from inequality_lab.factorial import experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--seeds", type=int, default=30)
    args = parser.parse_args()
    start = perf_counter()
    result = experiment(args.seeds, 20261206)
    secs = perf_counter() - start
    memory = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result.update(provenance=provenance(), wall_seconds=secs,
                  peak_rss_mib=memory / (1024**2 if sys.platform == "darwin" else 1024))
    write_new(args.output, json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n")
    print(f"{len(result['results'])} runs in {secs:.2f} seconds")


if __name__ == "__main__":
    main()
