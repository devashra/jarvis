"""Memória persistente de longo prazo: SQLite + sqlite-vec (busca vetorial), sem servidor.

Mesma interface pode ser migrada para PostgreSQL + pgvector na nuvem (ver CLOUD_OPTIONS.md).
Embeddings: FastEmbed multilíngue local (gratuito). Fallback: hashing determinístico (sem rede).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import struct
import time
from pathlib import Path

import numpy as np

from jarvis.config import settings

DIM = 384
FASTEMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class HashingEmbedder:
    name = "hashing-v1"

    def embed(self, texts: list[str]) -> list[np.ndarray]:
        out = []
        for t in texts:
            v = np.zeros(DIM, dtype=np.float32)
            t = t.lower()
            for i in range(len(t) - 2):
                h = int.from_bytes(hashlib.blake2b(t[i : i + 3].encode(), digest_size=4).digest(), "little")
                v[h % DIM] += 1.0
            out.append(v / (np.linalg.norm(v) or 1.0))
        return out


class FastEmbedder:
    name = FASTEMBED_MODEL

    def __init__(self):
        from fastembed import TextEmbedding

        self.model = TextEmbedding(FASTEMBED_MODEL, cache_dir=str(settings.models_dir / "fastembed"))

    def embed(self, texts: list[str]) -> list[np.ndarray]:
        return [np.asarray(v, dtype=np.float32) for v in self.model.embed(texts)]


def default_embedder():
    try:
        return FastEmbedder()
    except Exception:  # noqa: BLE001 - sem rede/modelo: cai para hashing
        return HashingEmbedder()


def _blob(v: np.ndarray) -> bytes:
    return struct.pack(f"{DIM}f", *v.tolist())


class MemoryStore:
    def __init__(self, db: Path | None = None, embedder=None):
        import sqlite_vec

        settings.ensure_dirs()
        self.db_path = db or settings.data_dir / "memory.db"
        self.embedder = embedder or default_embedder()
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.enable_load_extension(True)
        sqlite_vec.load(self.conn)
        self.conn.enable_load_extension(False)
        self.conn.executescript(f"""
            CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY, ts REAL, namespace TEXT, kind TEXT,
                text TEXT, meta TEXT, embedder TEXT);
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_vec USING vec0(embedding float[{DIM}]);
        """)

    def add(self, text: str, namespace: str = "global", kind: str = "fact", meta: dict | None = None) -> int:
        cur = self.conn.execute(
            "INSERT INTO memories(ts, namespace, kind, text, meta, embedder) VALUES(?,?,?,?,?,?)",
            (time.time(), namespace, kind, text, json.dumps(meta or {}, ensure_ascii=False), self.embedder.name),
        )
        rowid = cur.lastrowid
        assert rowid is not None
        self.conn.execute(
            "INSERT INTO memories_vec(rowid, embedding) VALUES(?, ?)", (rowid, _blob(self.embedder.embed([text])[0]))
        )
        self.conn.commit()
        return int(rowid)

    def search(self, query: str, k: int = 5, namespace: str | None = None) -> list[dict]:
        q = _blob(self.embedder.embed([query])[0])
        rows = self.conn.execute(
            "SELECT m.id, m.namespace, m.kind, m.text, m.meta, v.distance FROM memories_vec v "
            "JOIN memories m ON m.id = v.rowid WHERE v.embedding MATCH ? AND k = ? ORDER BY v.distance",
            (q, k * 3 if namespace else k),
        ).fetchall()
        res = [
            {"id": r[0], "namespace": r[1], "kind": r[2], "text": r[3], "meta": json.loads(r[4]), "distance": r[5]}
            for r in rows
            if namespace is None or r[1] == namespace
        ]
        return res[:k]

    def count(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0])
