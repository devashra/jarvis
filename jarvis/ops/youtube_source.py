"""Fonte de candidatos do Hunter: YouTube Data API v3 (oficial), somente metadados.

- Desativada sem YOUTUBE_API_KEY no .env (nenhum custo; cota gratuita diária de 10.000 unidades).
- search.list custa 100 unidades; videos.list/channels.list custam 1 (lotes de até 50 IDs).
- Cache em SQLite; consumo de cota registrado. Nunca baixa mídia.
"""

from __future__ import annotations

import os
import re
import time
from datetime import datetime

import httpx

from jarvis.ops.hunter import Candidate, ConnectionUnavailable
from jarvis.ops.state import TaskStore

API = "https://www.googleapis.com/youtube/v3"
COST = {"search": 100, "videos": 1, "channels": 1}
CACHE_TTL_S = 6 * 3600
DAILY_QUOTA = 10_000
_DUR = re.compile(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")


def iso_duration(s: str) -> float:
    m = _DUR.fullmatch(s or "")
    if not m:
        return 0.0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


class YouTubeSource:
    def __init__(self, store: TaskStore, key: str | None = None, client: httpx.Client | None = None):
        self.key = key if key is not None else os.environ.get("YOUTUBE_API_KEY", "")
        if not self.key:
            raise ConnectionUnavailable("YouTube Data API", "YOUTUBE_API_KEY ausente no .env")
        self.store = store
        self.http = client or httpx.Client(timeout=20)

    def _quota_used_today(self) -> int:
        return int(self.store.kv_get("yt_quota", time.strftime("%Y-%m-%d")) or 0)

    def _get(self, endpoint: str, params: dict) -> dict:
        ck = endpoint + "?" + "&".join(f"{k}={params[k]}" for k in sorted(params))
        hit = self.store.kv_get("yt_cache", ck, max_age_s=CACHE_TTL_S)
        if hit is not None:
            return hit
        used = self._quota_used_today()
        if used + COST[endpoint] > DAILY_QUOTA * 0.9:
            raise ConnectionUnavailable("YouTube Data API", "cota diária quase esgotada")
        r = self.http.get(f"{API}/{endpoint}", params={**params, "key": self.key})
        if r.status_code in (401, 403):
            raise ConnectionUnavailable("YouTube Data API", f"HTTP {r.status_code}")
        r.raise_for_status()
        data = r.json()
        self.store.kv_set("yt_quota", time.strftime("%Y-%m-%d"), used + COST[endpoint])
        self.store.kv_set("yt_cache", ck, data)
        return data

    def search(self, queries: list[str], limit: int = 30, lang: str = "pt") -> list[Candidate]:
        ids: list[str] = []
        for q in queries:
            if len(ids) >= limit:
                break
            d = self._get("search", {"part": "id", "q": q, "type": "video", "maxResults": 25,
                                     "relevanceLanguage": lang, "order": "viewCount"})
            for it in d.get("items", []):
                vid = it.get("id", {}).get("videoId")
                if vid and vid not in ids:
                    ids.append(vid)
        return self.details(ids[:limit])

    def details(self, ids: list[str]) -> list[Candidate]:
        out: list[Candidate] = []
        now = time.time()
        for i in range(0, len(ids), 50):
            d = self._get("videos", {"part": "snippet,contentDetails,statistics,status", "id": ",".join(ids[i:i + 50])})
            for it in d.get("items", []):
                sn, st, cd = it.get("snippet", {}), it.get("statistics", {}), it.get("contentDetails", {})
                pub = sn.get("publishedAt", "")
                prev = self.store.kv_get("yt_views", it["id"])
                restr = ""
                if cd.get("regionRestriction", {}).get("blocked") and "BR" in cd["regionRestriction"]["blocked"]:
                    restr = "bloqueado no Brasil"
                c = Candidate(
                    id=it["id"], titulo=sn.get("title", ""), url=f"https://www.youtube.com/watch?v={it['id']}",
                    autor=sn.get("channelTitle", ""), autor_id=sn.get("channelId", ""),
                    publicado_ts=datetime.fromisoformat(pub.replace("Z", "+00:00")).timestamp() if pub else 0,
                    duracao_s=iso_duration(cd.get("duration", "")), coletado_ts=now,
                    views=int(st["viewCount"]) if "viewCount" in st else None,
                    curtidas=int(st["likeCount"]) if "likeCount" in st else None,
                    comentarios=int(st["commentCount"]) if "commentCount" in st else None,
                    descricao=sn.get("description", "")[:2000], restricao=restr,
                    views_anteriores=prev["views"] if prev else None,
                    coletado_anterior_ts=prev["ts"] if prev else None,
                )
                if c.views is not None:
                    self.store.kv_set("yt_views", c.id, {"views": c.views, "ts": now})
                out.append(c)
        return out
