"""Perfis de canal independentes (config/channels/*.toml).

Um canal novo = um arquivo novo. Nada de reescrever a arquitetura.
Perfis de teste (teste = true) nunca entram na produção real.
"""

from __future__ import annotations

import os
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from jarvis.ops import ROOT

CHANNELS_DIR = ROOT / "config" / "channels"
_ID = re.compile(r"^[a-z][a-z0-9_-]{1,31}$")
FLOWS = {"bruto", "original_3d"}


@dataclass(frozen=True)
class Deliverables:
    curtos: int
    longo: int = 0
    longo_sob_pedido: bool = False
    curto_min_s: float = 70.0
    formato_curto: str = "9:16"
    longo_s: float = 480.0
    formato_longo: str = "16:9"


@dataclass(frozen=True)
class Channel:
    id: str
    nome: str
    fluxo: str
    pasta_pc: str
    entregas: Deliverables
    ativo: bool = True
    teste: bool = False
    brutos: str = "Brutos"
    finalizados: str = "Finalizados"
    ordem_brutos: str = "mais_antigo"
    fonte_unica: bool = True
    motor: str = ""
    hunter: dict = field(default_factory=dict)
    regras: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)

    @property
    def hunter_on(self) -> bool:
        return bool(self.hunter.get("habilitado")) and self.fluxo == "bruto"

    def quota(self, longo: bool | None = None) -> int:
        """Vídeos únicos esperados por rodada. longo=True força o longo sob pedido (GTA)."""
        n_long = self.entregas.longo
        if longo and self.entregas.longo_sob_pedido:
            n_long = max(n_long, 1)
        return self.entregas.curtos + n_long

    def brutos_dir(self, root: Path) -> Path:
        return root / self.pasta_pc / self.brutos

    def finalizados_dir(self, root: Path) -> Path:
        return root / self.pasta_pc / self.finalizados


class ChannelError(ValueError):
    pass


def parse(data: dict, origem: str = "?") -> Channel:
    cid = data.get("id", "")
    if not _ID.match(cid):
        raise ChannelError(f"{origem}: id inválido {cid!r}")
    if data.get("fluxo") not in FLOWS:
        raise ChannelError(f"{origem}: fluxo deve ser um de {sorted(FLOWS)}")
    if not data.get("pasta_pc") or ".." in str(data["pasta_pc"]) or os.path.isabs(str(data["pasta_pc"])):
        raise ChannelError(f"{origem}: pasta_pc deve ser um nome relativo, sem '..'")
    ent = data.get("entregas") or {}
    if int(ent.get("curtos", -1)) < 0:
        raise ChannelError(f"{origem}: entregas.curtos obrigatório")
    known = {"id", "nome", "fluxo", "pasta_pc", "entregas", "ativo", "teste", "brutos", "finalizados",
             "ordem_brutos", "fonte_unica", "motor", "hunter", "regras"}
    return Channel(
        id=cid,
        nome=data.get("nome", cid),
        fluxo=data["fluxo"],
        pasta_pc=data["pasta_pc"],
        entregas=Deliverables(**ent),
        ativo=bool(data.get("ativo", True)),
        teste=bool(data.get("teste", False)),
        brutos=data.get("brutos", "Brutos"),
        finalizados=data.get("finalizados", "Finalizados"),
        ordem_brutos=data.get("ordem_brutos", "mais_antigo"),
        fonte_unica=bool(data.get("fonte_unica", True)),
        motor=data.get("motor", ""),
        hunter=data.get("hunter") or {},
        regras=data.get("regras") or {},
        extra={k: v for k, v in data.items() if k not in known},
    )


def load_all(directory: Path | None = None, incluir_teste: bool = False) -> dict[str, Channel]:
    d = directory or CHANNELS_DIR
    out: dict[str, Channel] = {}
    pastas: dict[str, str] = {}
    for f in sorted(d.glob("*.toml")):
        ch = parse(tomllib.loads(f.read_text(encoding="utf-8")), f.name)
        if ch.teste and not incluir_teste:
            continue
        if ch.id in out:
            raise ChannelError(f"id duplicado: {ch.id}")
        if ch.pasta_pc.lower() in pastas:
            raise ChannelError(f"pasta_pc {ch.pasta_pc!r} usada por {pastas[ch.pasta_pc.lower()]} e {ch.id}")
        pastas[ch.pasta_pc.lower()] = ch.id
        out[ch.id] = ch
    return out


def active(directory: Path | None = None) -> dict[str, Channel]:
    return {k: c for k, c in load_all(directory).items() if c.ativo and not c.teste}


def expected_batch_total(chs: dict[str, Channel]) -> int:
    return sum(c.quota() for c in chs.values())
