import pytest

from jarvis.ops import protocol
from jarvis.ops.state import STATES, LoopLimit, TaskStore, TransitionError


def test_ten_states():
    assert len(STATES) == 10 and "WAITING_INPUT" in STATES and "WAITING_APPROVAL" in STATES


def test_idempotent_create_no_duplicates(store):
    a, c1 = store.create("gta", "corte 1", "video-editor", "k1")
    b, c2 = store.create("gta", "corte 1", "video-editor", "k1")
    assert c1 and not c2 and a.id == b.id and len(store.list()) == 1


def test_transitions_validated_and_logged(store, home):
    t, _ = store.create("gta", "x", "y", "k")
    store.transition(t.id, "RUNNING")
    with pytest.raises(TransitionError):
        store.transition(t.id, "COMPLETED")  # precisa passar por VALIDATING
    store.transition(t.id, "VALIDATING")
    done = store.transition(t.id, "COMPLETED", result={"ok": 1}, progress=1.0)
    assert done.result == {"ok": 1} and done.progress == 1.0
    assert [e["to_state"] for e in store.events(t.id)] == ["PENDING", "RUNNING", "VALIDATING", "COMPLETED"]
    assert list((home / "logs").glob("*.jsonl"))


def test_attempt_limits(store):
    t, _ = store.create("gta", "x", "y", "k")
    store.attempt(t.id, "h1")
    with pytest.raises(LoopLimit):
        store.attempt(t.id, "H1")  # mesma hipótese
    store.attempt(t.id, "h2")
    store.attempt(t.id, "h3")
    with pytest.raises(LoopLimit):
        store.attempt(t.id, "h4")


def test_recovery_after_interruption(home):
    s = TaskStore()
    t, _ = s.create("gta", "x", "y", "k")
    s.transition(t.id, "RUNNING")
    s2 = TaskStore()  # "reabriu o app"
    assert s2.recover() == [t.id] and s2.get(t.id).state == "PENDING"


def test_locks_prevent_concurrent_writers(store):
    assert store.acquire("arquivo.mp4", "a")
    assert not store.acquire("arquivo.mp4", "b")
    store.release("arquivo.mp4", "a")
    assert store.acquire("arquivo.mp4", "b")


def test_logs_redact_secrets(store, home):
    store.log("x", token="sk-ant-" + "a" * 30)
    txt = next((home / "logs").glob("*.jsonl")).read_text()
    assert "sk-ant-" not in txt and "SEGREDO-REMOVIDO" in txt


def test_protocol_strict():
    m = protocol.parse('{"task_id":"t1","agent":"titulos","status":"COMPLETED","summary":"ok"}')
    assert m.requires_approval is False
    with pytest.raises(ValueError):
        protocol.parse({"task_id": "t1", "agent": "a", "status": "FEITO", "summary": ""})
    with pytest.raises(ValueError):
        protocol.parse({"task_id": "t1", "agent": "a", "status": "COMPLETED", "summary": "", "raciocinio": "..."})
