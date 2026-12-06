"""Local report and preflight entry point."""

import argparse
import json
import os
import platform
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pydantic

from . import MODEL_VERSION
from .config import Scenario
from .scenarios import preview
from .simulation import run


def provenance():
    source = Path(__file__).parent
    digest = sha256()
    for path in sorted(source.glob("*.py")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    lock = source.parents[1] / "conda-osx-arm64.lock"
    return {
        "model_version": MODEL_VERSION, "source_sha256": digest.hexdigest(),
        "environment_lock_sha256": sha256(lock.read_bytes()).hexdigest() if lock.is_file() else None,
        "python": platform.python_version(), "numpy": np.__version__, "pydantic": pydantic.__version__,
        "platform": platform.platform(), "generator": "PCG64 with fixed stage and month keys",
    }


def write_new(path, data):
    """Publish complete JSON atomically without overwriting an existing result."""
    with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as out:
        temporary = Path(out.name)
        try:
            out.write(data)
            out.close()
            os.link(temporary, path)
        finally:
            temporary.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "preview", "defaults"))
    parser.add_argument("--config", type=Path, help="JSON scenario")
    parser.add_argument("--output", type=Path, help="New JSON file. Default is standard output.")
    args = parser.parse_args()
    try:
        config = Scenario.model_validate_json(args.config.read_text()) if args.config else Scenario()
        if args.action == "preview":
            data = preview(config)
        elif args.action == "defaults":
            data = config.model_dump(mode="json")
        else:
            result = run(config)
            data = {
                "status": result.status, "configuration": json.loads(result.configuration),
                "configuration_sha256": result.config_sha256, "tilt": result.tilt,
                "provenance": provenance(), "periods": result.periods, "snapshots": result.snapshots,
                "failure": result.failure,
            }
        encoded = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        if args.output:
            write_new(args.output, encoded)
        else:
            print(encoded, end="")
        return int(data.get("status") == "failed")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
