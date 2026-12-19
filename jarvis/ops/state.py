"""Estado persistente de tarefas (SQLite) com transições validadas, idempotência,
limite de tentativas, travas de recurso e log estruturado (JSONL).

Sobrevive a fechamento do app, reinício do Windows e limite de uso: tudo fica no disco.
"""

from __future__ import annotations

import builtins
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from jarvis.ops import jarvis_home
from jarvis.security.guard import redact

STATES = (
    "PENDING", "WAITING_INPUT", "RUNNING", "WAITING_APPROVAL", "BLOCKED",
    "VALIDATING", "COMPLETED", "FAILED", "CANCELLED", "PAUSED",
)
TERMINAL = {"COMPLETED", "CANCELLED"}
TRANSITIONS: dict[str, set[str]] = {
    "PENDING": {"RUNNING", "WAITING_INPUT", "BLOCKED", "CANCELLED", "PAUSED", "WAITING_APPROVAL"},
    "WAITING_INPUT": {"PENDING", "CANCELLED", "PAUSED", "COMPLETED"},  # COMPLETED = insumo chegou
    "RUNNING": {"VALIDATING", "FAILED", "PAUSED", "WAITING_APPROVAL", "BLOCKED", "PENDING", "CANCELLED",
                "WAITING_INPUT"},
    "WAITING_APPROVAL": {"PENDING", "RUNNING", "CANCELLED", "COMPLETED"},
    "BLOCKED": {"PENDING", "CANCELLED"},
    "VALIDATING": {"COMPLETED", "FAILED", "RUNNING"},
    "COMPLETED": set(),
    "FAILED": {"PENDING", "CANCELLED"},
    "CANCELLED": set(),
    "PAUSED": {"PENDING", "CANCELLED"},
}
MAX_ATTEMPTS = 3


class TransitionError(RuntimeError):
    pass


class LoopLimit(RuntimeError):
    """Tentativa recusada: limite atingido ou hipótese repetida."""


@dataclass
class Task:
    id: str
    idem_key: str
    channel: str
    objective: str
    owner: str
    inputs: dict
    deps: list
    state: str
    progress: float
    attempts: int
    hypotheses: list
    result: dict
    evidence: list
    cost: dict
    next_action: str
    created: float
    updated: float

    def as_dict(self) -> dict:
        return dict(self.__dict__)


_JSON_COLS = ("inputs", "deps", "hypotheses", "result", "evidence", "cost")


class TaskStore:
    def __init__(self, db: Path | None = None, log_dir: Path | None = None):
        home = jarvis_home()
        self.db = db or home / "state" / "tasks.db"
        self.log_dir = log_dir or home / "logs"
        self.db.parent.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        with self._c() as c:
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks(
                  id TEXT PRIMARY KEY, idem_key TEXT UNIQUE, channel TEXT, objective TEXT, owner TEXT,
                  inputs TEXT, deps TEXT, state TEXT, progress REAL, attempts INT, hypotheses TEXT,
                  result TEXT, evidence TEXT, cost TEXT, next_action TEXT, created REAL, updated REAL);
                CREATE TABLE IF NOT EXISTS events(task_id TEXT, ts REAL, frm TEXT, to_state TEXT, note TEXT);
                CREATE TABLE IF NOT EXISTS processed(fingerprint TEXT PRIMARY KEY, channel TEXT, path TEXT,
                  task_id TEXT, ts REAL);
                CREATE TABLE IF NOT EXISTS locks(resource TEXT PRIMARY KEY, owner TEXT, expires REAL);
                CREATE TABLE IF NOT EXISTS kv(ns TEXT, k TEXT, v TEXT, ts REAL, PRIMARY KEY(ns, k));
                """
            )

    @contextmanager
    def _c(self):
        c = sqlite3.connect(self.db, timeout=30)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()

    # ---------- log estruturado ----------
    def log(self, kind: str, **data) -> None:
        rec = {"ts": round(time.time(), 3), "kind": kind, **data}
        line = redact(json.dumps(rec, ensure_ascii=False, default=str))
        day = time.strftime("%Y-%m-%d")
        with open(self.log_dir / f"{day}.jsonl", "a", encoding="utf-8") as f:
            f.write(line + "\n")

    # ---------- tarefas ----------
    def _row(self, r: sqlite3.Row) -> Task:
        d = dict(r)
        for k in _JSON_COLS:
            d[k] = json.loads(d[k]) if d[k] else ({} if k in ("inputs", "result", "cost") else [])
        return Task(**d)

    def create(self, channel: str, objective: str, owner: str, idem_key: str, inputs: dict | None = None,
               deps: list | None = None, state: str = "PENDING", next_action: str = "") -> tuple[Task, bool]:
        """Cria a tarefa ou devolve a existente com a mesma chave (sem duplicar). Retorna (tarefa, criada?)."""
        if state not in STATES:
            raise TransitionError(f"estado inválido {state}")
        existing = self.by_key(idem_key)
        if existing:
            return existing, False
        now = time.time()
        tid = f"t_{uuid.uuid4().hex[:10]}"
        with self._c() as c:
            c.execute(
                "INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (tid, idem_key, channel, objective, owner, json.dumps(inputs or {}, ensure_ascii=False),
                 json.dumps(deps or []), state, 0.0, 0, "[]", "{}", "[]", "{}", next_action, now, now),
            )
            c.execute("INSERT INTO events VALUES(?,?,?,?,?)", (tid, now, None, state, "criada"))
        self.log("task.created", task=tid, channel=channel, state=state, key=idem_key)
        return self.get(tid), True

    def get(self, tid: str) -> Task:
        with self._c() as c:
            r = c.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
        if not r:
            raise KeyError(tid)
        return self._row(r)

    def by_key(self, key: str) -> Task | None:
        with self._c() as c:
            r = c.execute("SELECT * FROM tasks WHERE idem_key=?", (key,)).fetchone()
        return self._row(r) if r else None

    def list(self, state: str | None = None, channel: str | None = None) -> list[Task]:
        q, a = "SELECT * FROM tasks WHERE 1=1", builtins.list[str]()
        if state:
            q, a = q + " AND state=?", [*a, state]
        if channel:
            q, a = q + " AND channel=?", [*a, channel]
        with self._c() as c:
            return [self._row(r) for r in c.execute(q + " ORDER BY created", a).fetchall()]

    def transition(self, tid: str, to: str, note: str = "", **fields) -> Task:
        t = self.get(tid)
        if to not in TRANSITIONS.get(t.state, set()):
            raise TransitionError(f"{tid}: {t.state} → {to} não permitido")
        sets, args = ["state=?", "updated=?"], [to, time.time()]
        for k, v in fields.items():
            if k not in {"progress", "result", "evidence", "cost", "next_action"}:
                raise TransitionError(f"campo não editável: {k}")
            sets.append(f"{k}=?")
            args.append(json.dumps(v, ensure_ascii=False) if k in _JSON_COLS else v)
        with self._c() as c:
            c.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id=?", [*args, tid])  # noqa: S608  # nosec B608 - colunas fixas
            c.execute("INSERT INTO events VALUES(?,?,?,?,?)", (tid, time.time(), t.state, to, note))
        self.log("task.transition", task=tid, frm=t.state, to=to, note=note)
        return self.get(tid)

    def attempt(self, tid: str, hypothesis: str) -> Task:
        """Registra uma tentativa. Recusa a 4ª e recusa repetir a mesma hipótese."""
        t = self.get(tid)
        h = hypothesis.strip().lower()
        if not h:
            raise LoopLimit("toda tentativa precisa de uma hipótese explícita")
        if t.attempts >= MAX_ATTEMPTS:
            raise LoopLimit(f"{tid}: limite de {MAX_ATTEMPTS} tentativas atingido; registre justificativa técnica")
        if h in [x.lower() for x in t.hypotheses]:
            raise LoopLimit(f"{tid}: hipótese repetida sem mudança de estratégia")
        with self._c() as c:
            c.execute("UPDATE tasks SET attempts=?, hypotheses=?, updated=? WHERE id=?",
                      (t.attempts + 1, json.dumps([*t.hypotheses, hypothesis], ensure_ascii=False), time.time(), tid))
        self.log("task.attempt", task=tid, n=t.attempts + 1, hypothesis=hypothesis)
        return self.get(tid)

    def events(self, tid: str) -> builtins.list[dict]:
        with self._c() as c:
            return [dict(r) for r in c.execute("SELECT * FROM events WHERE task_id=? ORDER BY ts", (tid,))]

    def recover(self) -> builtins.list[str]:
        """Após uma interrupção: tarefas que estavam RUNNING/VALIDATING voltam para PENDING."""
        out: builtins.list[str] = []
        for t in self.list("RUNNING") + self.list("VALIDATING"):
            with self._c() as c:
                c.execute("UPDATE tasks SET state='PENDING', updated=? WHERE id=?", (time.time(), t.id))
                c.execute("INSERT INTO events VALUES(?,?,?,?,?)",
                          (t.id, time.time(), t.state, "PENDING", "recuperada após interrupção"))
            out.append(t.id)
        if out:
            self.log("task.recovered", tasks=out)
        return out

    def summary(self) -> dict[str, int]:
        with self._c() as c:
            return {r[0]: r[1] for r in c.execute("SELECT state, COUNT(*) FROM tasks GROUP BY state")}

    # ---------- arquivos já processados ----------
    def mark_processed(self, fingerprint: str, channel: str, path: str, task_id: str) -> None:
        with self._c() as c:
            c.execute("INSERT OR IGNORE INTO processed VALUES(?,?,?,?,?)",
                      (fingerprint, channel, path, task_id, time.time()))

    def is_processed(self, fingerprint: str) -> bool:
        with self._c() as c:
            return c.execute("SELECT 1 FROM processed WHERE fingerprint=?", (fingerprint,)).fetchone() is not None

    # ---------- travas (concorrência) ----------
    def acquire(self, resource: str, owner: str, ttl_s: float = 3600) -> bool:
        now = time.time()
        with self._c() as c:
            c.execute("DELETE FROM locks WHERE expires < ?", (now,))
            try:
                c.execute("INSERT INTO locks VALUES(?,?,?)", (resource, owner, now + ttl_s))
                return True
            except sqlite3.IntegrityError:
                r = c.execute("SELECT owner FROM locks WHERE resource=?", (resource,)).fetchone()
                return r is not None and r[0] == owner

    def release(self, resource: str, owner: str) -> None:
        with self._c() as c:
            c.execute("DELETE FROM locks WHERE resource=? AND owner=?", (resource, owner))

    # ---------- chave-valor (cache, seleções, observações) ----------
    def kv_set(self, ns: str, k: str, v) -> None:
        with self._c() as c:
            c.execute("INSERT OR REPLACE INTO kv VALUES(?,?,?,?)", (ns, k, json.dumps(v, ensure_ascii=False),
                                                                    time.time()))

    def kv_get(self, ns: str, k: str, max_age_s: float | None = None):
        with self._c() as c:
            r = c.execute("SELECT v, ts FROM kv WHERE ns=? AND k=?", (ns, k)).fetchone()
        if not r or (max_age_s is not None and time.time() - r[1] > max_age_s):
            return None
        return json.loads(r[0])

    def kv_items(self, ns: str) -> dict:
        with self._c() as c:
            return {r[0]: json.loads(r[1]) for r in c.execute("SELECT k, v FROM kv WHERE ns=?", (ns,))}
