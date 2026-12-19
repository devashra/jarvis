"""Roteiro, recebimento manual e validação das entregas, com vídeos sintéticos de TESTE."""

from pathlib import Path

import pytest

from jarvis.ops import channels as C
from jarvis.ops import intake, roteiro
from jarvis.ops.media_check import long_is_exact, probe

from .conftest import make_video, needs_ffmpeg

CH = C.active()


def root_with(tmp_path: Path, files: dict[str, float]) -> Path:
    root = tmp_path / "Videos Claude"
    for ch in CH.values():
        ch.brutos_dir(root).mkdir(parents=True, exist_ok=True)
    for rel, secs in files.items():
        make_video(root / rel, secs, 640, 360)
    return root


def test_profiles_and_batch_total():
    assert set(CH) == {"undefined", "gta", "roblox", "minecraft"}
    q = {k: c.quota() for k, c in CH.items()}
    assert q == {"undefined": 4, "gta": 3, "roblox": 3, "minecraft": 1}
    assert C.expected_batch_total(CH) == 11
    assert CH["gta"].quota(longo=True) == 4  # longo do GTA continua disponível sob pedido
    assert "novelinhas" not in CH and "novelinhas" in C.load_all()  # preservado, fora do perfil ativo


def test_test_profiles_are_isolated(tmp_path):
    d = tmp_path / "ch"
    d.mkdir()
    (d / "piloto.toml").write_text('id="piloto"\nnome="P"\nfluxo="bruto"\npasta_pc="P"\nteste=true\n'
                                   '[entregas]\ncurtos=3\n', encoding="utf-8")
    assert C.load_all(d) == {} and "piloto" in C.load_all(d, incluir_teste=True)
    assert C.active(d) == {}


def test_invalid_profile_rejected(tmp_path):
    with pytest.raises(C.ChannelError):
        C.parse({"id": "x1", "fluxo": "bruto", "pasta_pc": "../fora", "entregas": {"curtos": 1}})


@needs_ffmpeg
def test_empty_folders_wait_without_blocking_others(tmp_path, store):
    root = root_with(tmp_path, {})
    rep = roteiro.plan(CH, root, store, data="2026-12-20", wait_s=0)
    c = rep["canais"]
    assert c["undefined"]["status"] == "WAITING_INPUT" and c["gta"]["status"] == "WAITING_INPUT"
    assert c["roblox"]["planejados"] == 3 and c["minecraft"]["planejados"] == 1
    assert rep["total_esperado"] == 11 and rep["total_planejado"] == 4
    assert {t.channel for t in store.list("WAITING_INPUT")} == {"undefined", "gta"}
    make_video(CH["gta"].brutos_dir(root) / "chegou.mp4", 400, 640, 360)
    rep = roteiro.plan(CH, root, store, data="2026-12-20", wait_s=0)  # retomada pelo mesmo comando
    assert rep["canais"]["gta"]["planejados"] == 3 and rep["total_planejado"] == 7
    assert {t.channel for t in store.list("WAITING_INPUT")} == {"undefined"}


@needs_ffmpeg
def test_full_batch_eleven_and_rerun_does_not_duplicate(tmp_path, store):
    root = root_with(tmp_path, {"Canal Undefined/Brutos/podcast.mp4": 700, "Vídeos GTA/Brutos/gameplay.mp4": 400})
    rep = roteiro.plan(CH, root, store, data="2026-12-20", wait_s=0)
    assert rep["total_planejado"] == 11 and rep["lote_completo"]
    n = len(store.list())
    rep2 = roteiro.plan(CH, root, store, data="2026-12-20", wait_s=0)
    assert len(store.list()) == n and rep2["total_planejado"] == 11
    gta_tasks = [t.objective for t in store.list(channel="gta")]
    assert not any("longo" in o for o in gta_tasks)  # GTA sem longo por padrão
    assert sum("longo" in t.objective for t in store.list(channel="undefined")) == 1


@needs_ffmpeg
def test_gta_long_only_on_request(tmp_path, store):
    root = root_with(tmp_path, {"Vídeos GTA/Brutos/gameplay.mp4": 500})
    rep = roteiro.plan({"gta": CH["gta"]}, root, store, longo_gta=True, wait_s=0)
    assert rep["canais"]["gta"]["planejados"] == 4


@needs_ffmpeg
def test_short_source_gives_cuts_and_flags_long(tmp_path, store):
    root = root_with(tmp_path, {"Canal Undefined/Brutos/curto.mp4": 300})
    rep = roteiro.plan({"undefined": CH["undefined"]}, root, store, wait_s=0)
    u = rep["canais"]["undefined"]
    assert u["planejados"] == 3 and "longo pendente" in u["mensagem"]
    assert any("longo pendente" in t.objective and t.state == "WAITING_INPUT" for t in store.list())


@needs_ffmpeg
def test_partial_unstable_and_processed_files(tmp_path, store):
    root = root_with(tmp_path, {"Canal Undefined/Brutos/a.mp4": 3})
    b = CH["undefined"].brutos_dir(root)
    (b / "baixando.mp4.part").write_bytes(b"x" * 100)
    (b / "outro.crdownload").write_bytes(b"x")
    r1 = intake.scan(CH["undefined"], root, store, wait_s=10, now=1_000)
    assert r1.status == "WAITING_STABLE"
    r2 = intake.scan(CH["undefined"], root, store, wait_s=10, now=1_011)
    assert r2.status == "READY" and r2.escolhido["arquivo"] == "a.mp4"
    assert {i["motivo"] for i in r2.ignorados} == {"arquivo parcial"}
    store.mark_processed(r2.escolhido["fingerprint"], "undefined", "a.mp4", "t_x")
    assert intake.scan(CH["undefined"], root, store, wait_s=0).status == "WAITING_INPUT"


@needs_ffmpeg
def test_order_and_ambiguity(tmp_path, store):
    import os

    root = root_with(tmp_path, {"Canal Undefined/Brutos/novo.mp4": 2, "Canal Undefined/Brutos/velho.mp4": 3})
    b = CH["undefined"].brutos_dir(root)
    os.utime(b / "velho.mp4", (1, 1))
    assert intake.scan(CH["undefined"], root, store, wait_s=0).escolhido["arquivo"] == "velho.mp4"
    ch = C.parse({**_raw("undefined"), "ordem_brutos": "perguntar"})
    amb = intake.scan(ch, root, store, wait_s=0)
    assert amb.status == "AMBIGUOUS" and "novo.mp4" in amb.mensagem
    assert intake.scan(ch, root, store, wait_s=0, escolha="novo.mp4").escolhido["arquivo"] == "novo.mp4"


def _raw(cid):
    import tomllib

    return tomllib.loads((C.CHANNELS_DIR / f"{cid}.toml").read_text(encoding="utf-8"))


@needs_ffmpeg
def test_bruto_without_audio_or_corrupt_is_ignored(tmp_path, store):
    root = root_with(tmp_path, {})
    b = CH["gta"].brutos_dir(root)
    make_video(b / "mudo.mp4", 2, 640, 360, audio=False)
    (b / "quebrado.mp4").write_bytes(b"\x00" * 2048)
    r = intake.scan(CH["gta"], root, store, wait_s=0)
    assert r.status == "WAITING_INPUT"
    assert {i["arquivo"] for i in r.ignorados} == {"mudo.mp4", "quebrado.mp4"}


@needs_ffmpeg
def test_long_480_one_frame_tolerance(tmp_path):
    ok = probe(make_video(tmp_path / "l.mp4", 480, 320, 180))
    assert long_is_exact(ok)[0]
    bad = probe(make_video(tmp_path / "l2.mp4", 479.9, 320, 180))
    assert not long_is_exact(bad)[0]


@needs_ffmpeg
def test_validate_delivery(tmp_path):
    d = tmp_path / "Finalizados"
    for i in range(1, 4):
        make_video(d / f"u{i}_tema.mp4", 71, 216, 384, color=["red", "green", "blue"][i - 1])
        (d / f"thumb_u{i}_tema.jpg").write_bytes(b"jpg")
    make_video(d / "longo_tema.mp4", 480, 320, 180)
    (d / "thumb_longo_tema.jpg").write_bytes(b"jpg")
    (d / "TITULOS_E_HASHTAGS.txt").write_text(
        "u1_tema.mp4 u2_tema.mp4 u3_tema.mp4 longo_tema.mp4 #misterio", encoding="utf-8")
    r = roteiro.validate_delivery(CH["undefined"], d)
    assert r["ok"], r
    make_video(d / "u4_curto.mp4", 40, 216, 384)
    r = roteiro.validate_delivery(CH["undefined"], d)
    item = next(i for i in r["itens"] if i["arquivo"] == "u4_curto.mp4")
    assert any("< 70s" in e for e in item["erros"]) and "sem thumbnail" in item["erros"]
    assert not r["ok"]
    g = roteiro.validate_delivery(CH["gta"], d)
    assert g["avisos"] and not g["ok"]  # GTA não deveria ter longo por padrão
