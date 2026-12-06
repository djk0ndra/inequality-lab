"""Local immutable files for saved scenarios, experiments and runs."""

from contextvars import ContextVar
import gzip
import json
import os
import re
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from .config import Scenario

KINDS = ("scenarios", "runs", "experiments")
VALID_ID = re.compile(r"[0-9a-f]{32}\Z")


session_directory = ContextVar("session_directory", default=None)


def data_directory():
    if (directory := session_directory.get()) is not None:
        return directory
    custom = os.environ.get("INEQUALITY_LAB_DATA")
    return Path(custom).expanduser() if custom else Path(__file__).resolve().parents[2] / "runs" / "research"


def _path(kind, identifier):
    if kind not in KINDS or not VALID_ID.fullmatch(identifier):
        raise ValueError("Некорректный идентификатор записи.")
    return data_directory() / kind / f"{identifier}.json.gz"


def save(kind, name, payload):
    name = name.strip()
    if not name:
        raise ValueError("Введите название.")
    identifier = uuid4().hex
    target = _path(kind, identifier)
    meta = {"id": identifier, "name": name[:140], "kind": kind, "created": datetime.now().astimezone().isoformat(timespec="seconds")}
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
        temporary = Path(temp.name)
    try:
        with gzip.open(temporary, "wt", encoding="utf-8") as stream:
            json.dump(meta, stream, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            stream.write("\n")
            json.dump(payload, stream, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        if session_directory.get() is not None:
            files = list(data_directory().glob("*/*.json.gz"))
            if len(files) >= 30 or sum(f.stat().st_size for f in files) + temporary.stat().st_size > 64 * 1024**2:
                raise ValueError("Хранилище сессии заполнено. Скачайте результаты и откройте новую сессию.")
        os.link(temporary, target)
    finally:
        temporary.unlink()
    return meta


def listed(kind):
    if kind not in KINDS:
        raise ValueError(kind)
    items = []
    for path in (data_directory() / kind).glob("*.json.gz"):
        try:
            with gzip.open(path, "rt", encoding="utf-8") as stream:
                items.append(json.loads(stream.readline()))
        except (ValueError, OSError, EOFError):
            continue
    return sorted(items, key=lambda item: (item["created"], item["id"]), reverse=True)


def load(kind, identifier):
    with gzip.open(_path(kind, identifier), "rt", encoding="utf-8") as stream:
        meta = json.loads(stream.readline())
        return meta, json.load(stream)


def save_scenario(name, config):
    return save("scenarios", name, config.model_dump(mode="json"))


def load_scenario(identifier):
    return Scenario.model_validate(load("scenarios", identifier)[1])


def encode(data):
    return (json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()
