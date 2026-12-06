import pytest

from inequality_lab.config import Scenario
from inequality_lab.repository import listed, load, save_scenario
from inequality_lab.web.cloud import compute, session_scope


def test_cloud_storage_isolation_and_local_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("INEQUALITY_LAB_DATA", str(tmp_path))
    a, b = {}, {}
    with session_scope(a, True):
        record = save_scenario("test", Scenario())
    with session_scope(b, True):
        assert not listed("scenarios")
        with pytest.raises(FileNotFoundError):
            load("scenarios", record["id"])
    with session_scope(a, True):
        assert listed("scenarios") == [record]
    assert not listed("scenarios")


def test_cloud_budget_preserves_baseline():
    with session_scope({}, True):
        with compute([Scenario()]):
            with pytest.raises(ValueError, match="уже идёт"):
                with compute([Scenario()]):
                    pass
        with pytest.raises(ValueError, match="Лимит"):
            with compute([Scenario(months=121)]):
                pass
        with pytest.raises(ValueError, match="Лимит"):
            with compute([Scenario()] * 3, 5):
                pass
