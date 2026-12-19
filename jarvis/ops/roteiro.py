"""Contrato do comando ROTEIRO / Produzir todos (Prompt GOD 03 e 03.C).

plan(): cria as tarefas da rodada por canal, sem duplicar (idempotente) e sem bloquear
os outros canais quando um está sem bruto (WAITING_INPUT).
validate_delivery(): confere as entregas reais com ffprobe (quantidade, duração, proporção,
longo de 480 s ± 1 quadro, thumbnail, TXT de SEO, duplicatas).

Lote completo com insumos = Undefined 4 + GTA 3 + Roblox 3 + Minecraft 1 = 11 vídeos únicos.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from jarvis.ops import hunter as H
from jarvis.ops import intake
from jarvis.ops.channels import Channel
from jarvis.ops.media_check import fingerprint, long_is_exact, probe
from jarvis.ops.state import TaskStore

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp"}


@dataclass
class ChannelPlan:
    channel: str
    status: str
    planejados: int
    esperados: int
    tarefas: list[str] = field(default_factory=list)
    mensagem: str = ""
    fonte: dict | None = None


def plan(channels: dict[str, Channel], root: Path, store: TaskStore, data: str | None = None,
         longo_gta: bool = False, escolhas: dict[str, str] | None = None, wait_s: float = intake.STABLE_AFTER_S,
         now: float | None = None) -> dict:
    data = data or time.strftime("%Y-%m-%d")
    escolhas = escolhas or {}
    out: dict[str, ChannelPlan] = {}
    for cid, ch in channels.items():
        if not ch.ativo or ch.teste:
            continue
        try:
            out[cid] = _plan_channel(ch, root, store, data, longo_gta and cid == "gta", escolhas.get(cid), wait_s, now)
        except Exception as e:  # um canal com problema não para os demais
            store.log("roteiro.error", channel=cid, erro=str(e))
            out[cid] = ChannelPlan(cid, "FAILED", 0, ch.quota(), mensagem=str(e))
    total = sum(p.planejados for p in out.values())
    esperado = sum(p.esperados for p in out.values())
    rep = {"data": data, "total_planejado": total, "total_esperado": esperado,
           "lote_completo": total == esperado, "canais": {k: v.__dict__ for k, v in out.items()}}
    store.log("roteiro.plan", data=data, total=total, esperado=esperado)
    return rep


def _plan_channel(ch: Channel, root: Path, store: TaskStore, data: str, longo_extra: bool, escolha: str | None,
                  wait_s: float, now: float | None) -> ChannelPlan:
    esperados = ch.quota(longo=longo_extra)
    n_long = esperados - ch.entregas.curtos
    if ch.fluxo == "original_3d":
        ids = []
        for i in range(1, ch.entregas.curtos + 1):
            t, _ = store.create(ch.id, f"vídeo original {i}/{ch.entregas.curtos} ({ch.entregas.formato_curto}, "
                                f"≥{ch.entregas.curto_min_s:.0f}s) pelo motor {ch.motor or 'existente'}",
                                "video-producer", f"{data}:{ch.id}:original:{i}",
                                inputs={"motor": ch.motor, "min_s": ch.entregas.curto_min_s},
                                next_action="roteiro (7 papéis) → render no PC → QA → compliance")
            ids.append(t.id)
        return ChannelPlan(ch.id, "PLANNED", len(ids), esperados, ids)
    res = intake.scan(ch, root, store, wait_s=wait_s, now=now, escolha=escolha)
    if res.status != "READY":
        sel = H.pending(store, ch.id) if ch.hunter_on else None
        titulo = sel["vencedor"]["cand"]["titulo"] if sel and sel.get("vencedor") else None
        msg = res.mensagem or res.status
        if res.status == "AMBIGUOUS":
            msg = res.mensagem
        elif titulo:
            msg += f" · bruto aguardado: {titulo}"
        t, _ = store.create(ch.id, "aguardando bruto na pasta Brutos", "content-acquisition",
                            f"{data}:{ch.id}:aguardando", state="WAITING_INPUT", next_action=msg,
                            inputs={"ignorados": res.ignorados})
        return ChannelPlan(ch.id, "WAITING_INPUT", 0, esperados, [t.id], msg)
    src = res.escolhido or {}
    fp = src["fingerprint"]
    espera = store.by_key(f"{data}:{ch.id}:aguardando")
    if espera and espera.state == "WAITING_INPUT":
        store.transition(espera.id, "COMPLETED", f"bruto recebido: {src.get('arquivo')}", progress=1.0)
    avisos = [res.mensagem] if res.mensagem else []
    long_ok = n_long > 0 and src["duracao_s"] >= ch.entregas.longo_s
    ids = []
    for i in range(1, ch.entregas.curtos + 1):
        t, _ = store.create(ch.id, f"corte curto {i}/{ch.entregas.curtos} ({ch.entregas.formato_curto}, "
                            f"≥{ch.entregas.curto_min_s:.0f}s, trecho distinto)", "video-editor",
                            f"{data}:{ch.id}:{fp}:curto:{i}", inputs={"bruto": src},
                            next_action="highlight-detector → 7 papéis → edição → QA")
        ids.append(t.id)
    for i in range(1, n_long + 1):
        if long_ok:
            t, _ = store.create(ch.id, f"longo {ch.entregas.formato_longo} de {ch.entregas.longo_s:.0f}s exatos "
                                "(narrativa independente, sem repetição, congelamento ou velocidade alterada)",
                                "video-editor", f"{data}:{ch.id}:{fp}:longo:{i}", inputs={"bruto": src},
                                next_action="montar longo → validar 480 s ± 1 quadro")
        else:
            t, _ = store.create(ch.id, "longo pendente: bruto sem material suficiente", "content-acquisition",
                                f"{data}:{ch.id}:{fp}:longo:{i}", state="WAITING_INPUT", inputs={"bruto": src},
                                next_action="pedir outro bruto para o longo; não fabricar entrega")
        ids.append(t.id)
    planejados = ch.entregas.curtos + (n_long if long_ok else 0)
    if n_long and not long_ok:
        avisos.append("longo pendente: peça outro bruto")
    return ChannelPlan(ch.id, "PLANNED", planejados, esperados, ids, "; ".join(avisos), src)


# ---------------------------------------------------------------- validação das entregas
def _core(stem: str) -> str:
    s = stem.lower()
    for pre in ("thumb_", "capa_", "thumbnail_"):
        if s.startswith(pre):
            s = s[len(pre):]
    return s


def validate_delivery(ch: Channel, folder: Path, longo_extra: bool = False) -> dict:
    vids = sorted(p for p in folder.iterdir() if p.suffix.lower() in intake.VIDEO_EXT and p.is_file())
    imgs = [p for p in folder.iterdir() if p.suffix.lower() in IMG_EXT]
    txts = [p.read_text(encoding="utf-8", errors="ignore") for p in folder.glob("*.txt")]
    seen: dict[str, str] = {}
    itens, curtos, longos, problemas = [], 0, 0, []
    for v in vids:
        info = probe(v)
        item = {"arquivo": v.name, **info.as_dict(), "erros": []}
        e = item["erros"]
        fp = fingerprint(v)
        if fp in seen:
            e.append(f"duplicata de {seen[fp]} (não conta como vídeo único)")
        seen.setdefault(fp, v.name)
        is_long = info.proporcao == ch.entregas.formato_longo and info.duracao_s > 300
        item["tipo"] = "longo" if is_long else "curto"
        if not info.ok:
            e.append(info.erro)
        if not info.tem_audio:
            e.append("sem áudio")
        if is_long:
            ok, msg = long_is_exact(info, ch.entregas.longo_s)
            item["longo_check"] = msg
            if not ok:
                e.append("longo fora de 08:00 ± 1 quadro: " + msg)
        else:
            if info.proporcao != ch.entregas.formato_curto:
                e.append(f"proporção {info.proporcao} ≠ {ch.entregas.formato_curto}")
            if info.duracao_s < ch.entregas.curto_min_s:
                e.append(f"duração {info.duracao_s:.1f}s < {ch.entregas.curto_min_s:.0f}s")
        core = _core(v.stem)
        if not any(_core(i.stem) in core or core in _core(i.stem) for i in imgs):
            e.append("sem thumbnail")
        if not any(v.name in t and "#" in t for t in txts):
            e.append("sem TXT de SEO citando o arquivo")
        if not e:
            if is_long:
                longos += 1
            else:
                curtos += 1
        else:
            problemas.append(v.name)
        itens.append(item)
    exp_long = ch.quota(longo=longo_extra) - ch.entregas.curtos
    avisos = []
    if longos > exp_long:
        avisos.append(f"{longos - exp_long} longo(s) além do pedido (o longo deste canal é só sob pedido)")
    ok = curtos >= ch.entregas.curtos and longos == exp_long and not problemas
    return {"avisos": avisos,"channel": ch.id, "ok": ok, "curtos_validos": curtos, "longos_validos": longos,
            "esperado": {"curtos": ch.entregas.curtos, "longos": exp_long}, "problemas": problemas, "itens": itens}
