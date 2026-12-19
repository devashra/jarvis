"""Content Hunter + Virality Analyst (Prompt GOD 03.A, 03.B; papéis 39 e 40).

Pontuação editorial 0–100 calculada por código local. Não é probabilidade calibrada nem
previsão de alcance. O Hunter só recomenda: nunca baixa vídeos.
"""

from __future__ import annotations

import math
import time
import unicodedata
from dataclasses import asdict, dataclass, field

from jarvis.ops.channels import Channel
from jarvis.ops.state import TaskStore

WEIGHTS_VERSION = "w1-2026-12-19"
DEFAULT_WEIGHTS = {
    "crescimento": 25,
    "relativo_autor": 15,
    "curtidas_mil": 15,
    "comentarios_mil": 15,
    "afinidade": 15,
    "potencial": 15,
}
MIN_CONFIDENCE = 0.5
MIN_SCORE = 40.0
SMOOTH_VIEWS = 2000.0          # prior para suavizar taxas com pouca amostra
SELECTION_TTL_S = 7 * 24 * 3600


class ConnectionUnavailable(RuntimeError):
    """Uma integração necessária (ex.: YouTube Data API) não está disponível."""

    def __init__(self, nome: str, motivo: str = ""):
        super().__init__(f"{nome} indisponível{': ' + motivo if motivo else ''}")
        self.nome = nome


@dataclass
class Candidate:
    id: str
    titulo: str
    url: str = ""
    autor: str = ""
    autor_id: str = ""
    plataforma: str = "youtube"
    publicado_ts: float = 0.0
    duracao_s: float = 0.0
    coletado_ts: float = 0.0
    views: int | None = None
    curtidas: int | None = None          # None = oculto/indisponível (nunca vira zero)
    comentarios: int | None = None       # None = desativados/indisponíveis
    descricao: str = ""
    capitulos: int = 0
    autor_mediana_views: float | None = None
    restricao: str = ""                  # motivo conhecido que impede o uso proposto
    views_anteriores: int | None = None  # coleta anterior (para crescimento recente)
    coletado_anterior_ts: float | None = None


@dataclass
class Scored:
    cand: Candidate
    score: float
    confianca: float
    sinais: dict = field(default_factory=dict)
    pesos_usados: dict = field(default_factory=dict)
    observacoes: list = field(default_factory=list)


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _pct_rank(values: dict[str, float | None]) -> dict[str, float | None]:
    """Normaliza por percentil dentro do grupo comparável (0..1). Ausentes continuam ausentes."""
    xs = sorted(v for v in values.values() if v is not None)
    if not xs:
        return dict.fromkeys(values)
    out: dict[str, float | None] = {}
    n = len(xs)
    for k, v in values.items():
        if v is None:
            out[k] = None
        elif n == 1:
            out[k] = 0.5
        else:
            below = sum(1 for x in xs if x < v)
            equal = sum(1 for x in xs if x == v)
            out[k] = (below + 0.5 * (equal - 1)) / (n - 1)
    return out


def _group(c: Candidate, now: float) -> tuple:
    idade_d = max(0.0, (now - c.publicado_ts) / 86400) if c.publicado_ts else -1
    faixa = "?" if idade_d < 0 else next((n for lim, n in ((7, "<7d"), (30, "<30d"), (365, "<365d")) if idade_d < lim),
                                         "velho")
    formato = "curto" if 0 < c.duracao_s <= 180 else "longo"
    return (c.plataforma, formato, faixa)


def _discard(c: Candidate, ch: Channel, processed: set[str], seen: set[str]) -> str:
    if c.id in seen:
        return "duplicata"
    if c.id in processed:
        return "fonte já processada"
    if c.restricao:
        return f"restrição: {c.restricao}"
    dmin = float(ch.hunter.get("duracao_min_s", 0))
    if dmin and c.duracao_s < dmin:
        return f"duração {c.duracao_s:.0f}s < {dmin:.0f}s"
    if _affinity(c, ch) == 0:
        return "incompatível com o canal"
    return ""


def _affinity(c: Candidate, ch: Channel) -> float:
    words = [_norm(w) for w in ch.hunter.get("palavras_canal", [])]
    if not words:
        return 0.5
    text = _norm(f"{c.titulo} {c.descricao}")
    hits = sum(1 for w in words if w in text)
    return min(1.0, hits / 3)


def _potential(c: Candidate, ch: Channel) -> float:
    """Inferência: material para 3 trechos distintos (+ longo no Undefined). Duração isolada não comprova."""
    need = 3 * ch.entregas.curto_min_s + (ch.entregas.longo_s if ch.entregas.longo else 0)
    base = min(1.0, c.duracao_s / max(need, 1))
    bonus = min(0.2, 0.05 * c.capitulos)
    return min(1.0, base * 0.8 + bonus + (0.2 if c.duracao_s >= need else 0))


def score(cands: list[Candidate], ch: Channel, processed: set[str] | None = None,
          weights: dict | None = None, now: float | None = None) -> tuple[list[Scored], list[dict]]:
    now = time.time() if now is None else now
    w = dict(weights or ch.hunter.get("pesos") or DEFAULT_WEIGHTS)
    processed = processed or set()
    kept: list[Candidate] = []
    discarded: list[dict] = []
    seen: set[str] = set()
    for c in cands:
        motivo = _discard(c, ch, processed, seen)
        seen.add(c.id)
        if motivo:
            discarded.append({"id": c.id, "titulo": c.titulo, "motivo": motivo})
        else:
            kept.append(c)
    raw: dict[str, dict[str, float | None]] = {}
    notes: dict[str, list] = {}
    for c in kept:
        n = notes.setdefault(c.id, [])
        v = c.views
        g = None
        if v is not None and c.views_anteriores is not None and c.coletado_anterior_ts:
            dt_h = (c.coletado_ts - c.coletado_anterior_ts) / 3600
            if dt_h > 0:
                g = max(0.0, (v - c.views_anteriores) / dt_h)
                n.append("crescimento por diferença entre coletas")
        elif v is not None and c.publicado_ts:
            idade_h = max(1.0, (now - c.publicado_ts) / 3600)
            g = v / idade_h
            n.append("crescimento aproximado (views/hora desde a publicação, primeira coleta)")
        rel = None
        if v is not None and c.autor_mediana_views:
            rel = math.log1p(v) - math.log1p(c.autor_mediana_views)
        raw[c.id] = {"crescimento": g, "relativo_autor": rel}
    # taxas suavizadas: prior = taxa média do grupo disponível
    for key, attr in (("curtidas_mil", "curtidas"), ("comentarios_mil", "comentarios")):
        pares = [(getattr(c, attr), c.views) for c in kept if getattr(c, attr) is not None and c.views]
        prior = (sum(a for a, _ in pares) / sum(b for _, b in pares)) if pares else 0.0
        for c in kept:
            a = getattr(c, attr)
            if a is None or not c.views:
                raw[c.id][key] = None
                notes[c.id].append(f"{attr} ausentes: peso redistribuído")
            else:
                raw[c.id][key] = 1000 * (a + prior * SMOOTH_VIEWS) / (c.views + SMOOTH_VIEWS)
    # normalização por grupo comparável
    norm: dict[str, dict[str, float | None]] = {c.id: {} for c in kept}
    groups: dict[tuple, list[Candidate]] = {}
    for c in kept:
        groups.setdefault(_group(c, now), []).append(c)
    for members in groups.values():
        for key in ("crescimento", "relativo_autor", "curtidas_mil", "comentarios_mil"):
            ranks = _pct_rank({c.id: raw[c.id][key] for c in members})
            for cid, r in ranks.items():
                norm[cid][key] = r
    out: list[Scored] = []
    for c in kept:
        s = norm[c.id]
        s["afinidade"] = _affinity(c, ch)
        s["potencial"] = _potential(c, ch)
        avail = {k: w[k] for k in w if s.get(k) is not None}
        total_w = sum(avail.values())
        if c.views is None or total_w == 0:
            discarded.append({"id": c.id, "titulo": c.titulo, "motivo": "sem métricas mínimas"})
            continue
        sc = 100 * sum(s[k] * avail[k] for k in avail) / total_w
        group_n = len(groups[_group(c, now)])
        conf = (total_w / sum(w.values())) * min(1.0, group_n / 5)
        out.append(Scored(c, round(sc, 1), round(conf, 2), {k: (None if v is None else round(v, 3))
                                                             for k, v in s.items()},
                          {k: round(100 * v / total_w, 1) for k, v in avail.items()}, notes[c.id]))
    out.sort(key=lambda x: (x.score, x.confianca, -abs(x.cand.duracao_s - 900), x.cand.publicado_ts), reverse=True)
    return out, discarded


def pick(scored: list[Scored]) -> tuple[Scored | None, list[Scored]]:
    """Vencedor só com evidência mínima; o resto vira reserva interna."""
    valid = [s for s in scored if s.confianca >= MIN_CONFIDENCE and s.score >= MIN_SCORE]
    if not valid:
        return None, []
    return valid[0], valid[1:6]


# ---------- persistência das seleções ----------
def save_selection(store: TaskStore, channel: str, winner: Scored | None, reserves: list[Scored],
                   discarded: list[dict]) -> dict:
    rec = {
        "channel": channel,
        "ts": time.time(),
        "pesos": WEIGHTS_VERSION,
        "status": "RECOMENDADO" if winner else "SEM_CANDIDATO",
        "vencedor": _pack(winner) if winner else None,
        "reservas": [_pack(r) for r in reserves],
        "rejeitados": [],
        "descartados": discarded[:50],
    }
    store.kv_set("hunter_selection", channel, rec)
    store.log("hunter.selection", channel=channel, status=rec["status"],
              id=winner.cand.id if winner else None, pesos=WEIGHTS_VERSION)
    return rec


def _pack(s: Scored) -> dict:
    return {"cand": asdict(s.cand), "score": s.score, "confianca": s.confianca, "sinais": s.sinais,
            "pesos_usados": s.pesos_usados, "observacoes": s.observacoes}


def pending(store: TaskStore, channel: str) -> dict | None:
    """Seleção ainda válida (reaproveitada até nova busca explícita ou expiração)."""
    return store.kv_get("hunter_selection", channel, max_age_s=SELECTION_TTL_S)


def next_pick(store: TaskStore, channel: str) -> dict:
    """'Próximo Hunter <canal>': rejeita a escolha atual e promove a próxima reserva."""
    rec = store.kv_get("hunter_selection", channel)
    if not rec or not rec.get("vencedor"):
        return {"channel": channel, "status": "SEM_CANDIDATO", "vencedor": None}
    rec["rejeitados"].append(rec["vencedor"]["cand"]["id"])
    restantes = [r for r in rec["reservas"] if r["cand"]["id"] not in rec["rejeitados"]]
    rec["vencedor"] = restantes[0] if restantes else None
    rec["reservas"] = restantes[1:]
    rec["status"] = "RECOMENDADO" if rec["vencedor"] else "SEM_CANDIDATO"
    store.kv_set("hunter_selection", channel, rec)
    store.log("hunter.next", channel=channel, rejeitados=rec["rejeitados"])
    return rec


# ---------- saída para o Daniel ----------
LABEL = {"undefined": "Undefined", "gta": "GTA"}


def _line(rec: dict | Exception | None) -> str:
    if isinstance(rec, ConnectionUnavailable):
        return f"Conexão indisponível: {rec.nome}"
    if isinstance(rec, Exception):
        return f"Falha: {rec}"
    if not rec or not rec.get("vencedor"):
        return "Sem candidato validado"
    return rec["vencedor"]["cand"]["titulo"]


def _ordered(results: dict) -> dict:
    order = list(LABEL)
    return dict(sorted(results.items(), key=lambda kv: order.index(kv[0]) if kv[0] in order else 99))


def format_short(results: dict[str, dict | Exception | None]) -> str:
    """Saída curta do comando Hunter: só o título original exato."""
    results = _ordered(results)
    if len(results) == 1:
        return _line(next(iter(results.values())))
    return "\n".join(f"{LABEL.get(k, k)} — {_line(v)}" for k, v in results.items())


def format_details(results: dict[str, dict | Exception | None]) -> str:
    """'Hunter detalhes': fonte, URL, autor, data, sinais, limitações e justificativa."""
    blocks = []
    for k, rec in _ordered(results).items():
        head = f"## {LABEL.get(k, k)}"
        if isinstance(rec, Exception) or not rec or not rec.get("vencedor"):
            blocks.append(f"{head}\n{_line(rec)}")
            continue
        v = rec["vencedor"]
        c = v["cand"]
        data = time.strftime("%d/%m/%Y", time.localtime(c["publicado_ts"])) if c["publicado_ts"] else "?"
        lim = sorted(set(v["observacoes"])) + [
            "índice editorial, não é probabilidade calibrada nem previsão de alcance",
            "retenção de terceiros não é pública e não foi usada",
        ]
        blocks.append("\n".join([
            head,
            f"Título: {c['titulo']}",
            f"Fonte: {c['plataforma']} · ID {c['id']}",
            f"URL: {c['url'] or '?'}",
            f"Autor: {c['autor'] or '?'} · Publicado: {data} · Duração: {c['duracao_s'] / 60:.1f} min",
            f"Índice: {v['score']}/100 · Confiança: {v['confianca']} · Pesos {rec['pesos']}: {v['pesos_usados']}",
            f"Sinais normalizados: {v['sinais']}",
            f"Views: {c['views']} · Curtidas: {c['curtidas']} · Comentários: {c['comentarios']}",
            "Limitações: " + "; ".join(lim),
            "Justificativa: maior índice entre candidatos com confiança mínima no grupo comparável; "
            "afinidade e potencial são inferências editoriais, os demais sinais são observação direta.",
            f"Reservas internas: {len(rec['reservas'])}",
        ]))
    return "\n\n".join(blocks)
