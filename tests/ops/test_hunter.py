import time

import httpx
import pytest

from jarvis.ops import channels as C
from jarvis.ops import hunter as H
from jarvis.ops import hunter_run
from jarvis.ops.youtube_source import YouTubeSource, iso_duration

NOW = time.time()
CH = C.load_all()


def cand(i, **kw):
    base = dict(id=f"v{i}", titulo=f"Daniel Mastral revela segredo do ocultismo {i} | podcast", duracao_s=1500,
                publicado_ts=NOW - 5 * 86400, coletado_ts=NOW, views=100_000 * i, curtidas=4000 * i,
                comentarios=300 * i, autor="Podcast X")
    base.update(kw)
    return H.Candidate(**base)


def test_weights_sum_100():
    assert sum(H.DEFAULT_WEIGHTS.values()) == 100


def test_discards_short_duplicate_processed_incompatible():
    cs = [cand(1), cand(1), cand(2, duracao_s=300), cand(3), cand(4, titulo="Receita de bolo de cenoura"),
          cand(5, restricao="bloqueado no Brasil")]
    scored, disc = H.score(cs, CH["undefined"], processed={"v3"}, now=NOW)
    motivos = {d["id"]: d["motivo"] for d in disc}
    assert motivos["v1"] == "duplicata"
    assert motivos["v2"].startswith("duração 300s < 480s")
    assert motivos["v3"] == "fonte já processada"
    assert motivos["v4"] == "incompatível com o canal"
    assert motivos["v5"].startswith("restrição")
    assert [s.cand.id for s in scored] == ["v1"]


def test_score_range_and_missing_metrics_not_zero():
    cs = [cand(i) for i in range(1, 7)] + [cand(9, comentarios=None, curtidas=None)]
    scored, _ = H.score(cs, CH["undefined"], now=NOW)
    assert all(0 <= s.score <= 100 for s in scored)
    hidden = next(s for s in scored if s.cand.id == "v9")
    assert hidden.sinais["curtidas_mil"] is None and hidden.sinais["comentarios_mil"] is None
    assert "curtidas_mil" not in hidden.pesos_usados
    assert abs(sum(hidden.pesos_usados.values()) - 100) < 0.5
    full = next(s for s in scored if s.cand.id == "v6")
    assert hidden.confianca < full.confianca


def test_no_winner_without_evidence():
    scored, _ = H.score([cand(1)], CH["undefined"], now=NOW)  # grupo de 1: confiança baixa
    win, _ = H.pick(scored)
    assert win is None
    assert H.format_short({"undefined": None}) == "Sem candidato validado"


def test_views_missing_is_not_scored():
    scored, disc = H.score([cand(1, views=None)], CH["undefined"], now=NOW)
    assert not scored and disc[0]["motivo"] == "sem métricas mínimas"


def test_growth_uses_snapshot_diff_when_available():
    c = cand(1, views=10_000, views_anteriores=4_000, coletado_anterior_ts=NOW - 3600 * 2)
    scored, _ = H.score([c, *[cand(i) for i in range(2, 7)]], CH["undefined"], now=NOW)
    s = next(x for x in scored if x.cand.id == "v1")
    assert any("diferença entre coletas" in o for o in s.observacoes)


def _fake_source(cands_by_query):
    class Src:
        def __init__(self, store):
            pass

        def search(self, queries, limit=30):
            return [c for q in queries for c in cands_by_query.get(q, [])][:limit]

    return Src


def test_output_formats_two_channels_one_channel_and_details(store):
    und = [cand(i) for i in range(1, 7)]
    gta = [cand(i + 10, titulo=f"GTA 6 detalhes escondidos no mapa #{i}", duracao_s=900) for i in range(1, 7)]
    q = {CH["undefined"].hunter["consultas"][0]: und, CH["gta"].hunter["consultas"][0]: gta}
    rs = hunter_run.run(CH, store, source_factory=_fake_source(q))
    out = H.format_short(rs)
    lines = out.splitlines()
    assert lines[0] == f"Undefined — {und[-1].titulo}"  # título original exato, sem texto extra
    assert lines[1].startswith("GTA — GTA 6 detalhes escondidos no mapa #")
    one = H.format_short({"gta": rs["gta"]})
    assert "—" not in one.split("#")[0] and one == rs["gta"]["vencedor"]["cand"]["titulo"]
    det = H.format_details(rs)
    assert "URL:" in det and "Limitações:" in det and "Autor:" in det


def test_unavailable_connection_is_reported_per_channel(store):
    rs = hunter_run.run(CH, store, only="gta")  # sem YOUTUBE_API_KEY no ambiente de teste
    assert H.format_short(rs) == "Conexão indisponível: YouTube Data API"


def test_next_hunter_excludes_rejected(store):
    und = [cand(i) for i in range(1, 7)]
    q = {CH["undefined"].hunter["consultas"][0]: und}
    rs = hunter_run.run(CH, store, only="undefined", source_factory=_fake_source(q))
    first = rs["undefined"]["vencedor"]["cand"]["id"]
    nxt = H.next_pick(store, "undefined")
    assert nxt["vencedor"]["cand"]["id"] != first and first in nxt["rejeitados"]
    rs2 = hunter_run.run(CH, store, only="undefined", source_factory=_fake_source(q))
    assert rs2["undefined"]["vencedor"]["cand"]["id"] != first  # nova rodada também exclui o rejeitado


def test_youtube_source_quota_cache_and_no_media(store):
    calls = []

    def handler(req: httpx.Request):
        calls.append(req.url.path)
        assert "download" not in str(req.url)
        if req.url.path.endswith("/search"):
            return httpx.Response(200, json={"items": [{"id": {"videoId": "abc"}}]})
        return httpx.Response(200, json={"items": [{
            "id": "abc", "snippet": {"title": "Título Original", "channelTitle": "Autor",
                                     "publishedAt": "2026-12-01T00:00:00Z", "description": ""},
            "contentDetails": {"duration": "PT12M5S"}, "statistics": {"viewCount": "1000"}, "status": {}}]})

    src = YouTubeSource(store, key="TESTE", client=httpx.Client(transport=httpx.MockTransport(handler)))
    a = src.search(["q"])
    b = src.search(["q"])  # cache
    assert a[0].titulo == "Título Original" and a[0].duracao_s == 725
    assert a[0].curtidas is None and a[0].comentarios is None  # ocultos ≠ zero
    assert len(calls) == 2 and b[0].id == "abc"
    assert store.kv_get("yt_quota", time.strftime("%Y-%m-%d")) == 101


def test_iso_duration():
    assert iso_duration("PT1H2M3S") == 3723 and iso_duration("PT45S") == 45 and iso_duration("x") == 0


def test_missing_key_raises(monkeypatch, store):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    with pytest.raises(H.ConnectionUnavailable):
        YouTubeSource(store)
