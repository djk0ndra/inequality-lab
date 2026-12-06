"""Community Cloud session isolation and application-level compute limits."""

from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore

from ..repository import session_directory

_cloud = ContextVar("cloud_session", default=False)
_slot = BoundedSemaphore(1)


@contextmanager
def session_scope(state, enabled):
    directory = None
    if enabled:
        if "_cloud_workspace" not in state:
            state["_cloud_workspace"] = TemporaryDirectory(prefix="inequality-lab-")
        directory = Path(state["_cloud_workspace"].name)
    token = _cloud.set(enabled)
    storage = session_directory.set(directory)
    try:
        yield
    finally:
        session_directory.reset(storage)
        _cloud.reset(token)


def check(config):
    if not _cloud.get():
        return
    n, f, t = config.households, config.firms, config.months
    cadence = config.numerical.snapshot_every
    snapshots = 2 + ((t - 1) // cadence if cadence else 0)
    if (n > 2000 or f > 40 or t > 120 or n * t > 120000 or n * snapshots > 30000
            or len(config.ownership.entries) > 20000 or len(config.measurement.classes.labels) > 50
            or max(config.labor.sample, config.labor.rounds, config.goods.sample, config.goods.rounds) > 8):
        raise ValueError("Лимит облака: 2 000 домохозяйств, 40 фирм, 120 месяцев, "
                         "120 000 домохозяйство-месяцев, 30 000 индивидуальных записей в снимках, "
                         "20 000 явных долей, 50 классов и до 8 раундов или кандидатов.")


@contextmanager
def compute(configs, replicates=1):
    if not _cloud.get():
        yield
        return
    for config in configs:
        check(config)
    if (len(configs) * replicates > 12
            or sum(c.households * c.months for c in configs) * replicates > 450000):
        raise ValueError("Лимит облака: 12 прогонов и 450 000 домохозяйство-месяцев на эксперимент.")
    if not _slot.acquire(blocking=False):
        raise ValueError("В облаке уже идёт вычисление. Повторите попытку после его завершения.")
    try:
        yield
    finally:
        _slot.release()
