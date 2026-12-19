"""Execução do comando Hunter por canal, isolando falhas de cada canal."""

from __future__ import annotations

from collections.abc import Callable

from jarvis.ops import hunter as H
from jarvis.ops.channels import Channel
from jarvis.ops.state import TaskStore

SourceFactory = Callable[[TaskStore], object]


def _default_source(store: TaskStore):
    from jarvis.ops.youtube_source import YouTubeSource

    return YouTubeSource(store)


def run(channels: dict[str, Channel], store: TaskStore, only: str | None = None,
        source_factory: SourceFactory | None = None, limit: int = 30) -> dict[str, dict | Exception | None]:
    """Busca, pontua e salva a seleção de cada canal com Hunter (Undefined e GTA, separadamente)."""
    alvo = {k: c for k, c in channels.items() if c.hunter_on and (only is None or k == only)}
    results: dict[str, dict | Exception | None] = {}
    for cid, ch in alvo.items():
        try:
            src = (source_factory or _default_source)(store)
            processed = set(store.kv_items("hunter_processed_ids").keys())
            rejected = set()
            prev = store.kv_get("hunter_selection", cid)
            if prev:
                rejected = set(prev.get("rejeitados", []))
            cands = src.search(list(ch.hunter.get("consultas", [])), limit=limit)  # type: ignore[attr-defined]
            scored, discarded = H.score(cands, ch, processed | rejected)
            win, res = H.pick(scored)
            results[cid] = H.save_selection(store, cid, win, res, discarded)
        except H.ConnectionUnavailable as e:
            store.log("hunter.unavailable", channel=cid, erro=str(e))
            results[cid] = e
        except Exception as e:  # falha de um canal não derruba o outro
            store.log("hunter.error", channel=cid, erro=str(e))
            results[cid] = e
    return results
