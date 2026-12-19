import json
import os
import stat
import subprocess
import sys
from pathlib import Path

from jarvis.ops import codex, hardware

ROOT = Path(__file__).resolve().parents[2]


def test_codex_missing_is_reported_not_simulated(monkeypatch):
    monkeypatch.setattr(codex, "binary", lambda: None)
    r = codex.ask("revise", Path("."))
    assert r.status == "INDISPONIVEL" and r.saida == "" and r.estruturado is None


def test_codex_recursion_blocked(monkeypatch):
    monkeypatch.setenv("JARVIS_CODEX_DEPTH", "1")
    assert codex.ask("x", Path(".")).status == "RECUSADO"


def _fake_codex(tmp_path, login_rc=0, login_msg="Logged in using ChatGPT"):
    """Duplo de TESTE do binário (valida só os argumentos que a ponte envia)."""
    f = tmp_path / "codex"
    f.write_text(f"""#!/usr/bin/env python3
import sys, json, pathlib
a = sys.argv[1:]
if a == ["--version"]: print("codex-cli TESTE"); sys.exit(0)
if a[:2] == ["login", "status"]: print({login_msg!r}); sys.exit({login_rc})
assert a[0] == "exec" and "--sandbox" in a and a[a.index("--sandbox")+1] == "read-only"
out = a[a.index("--output-last-message")+1]
pathlib.Path(out).write_text(json.dumps({{"veredito": "ok", "prompt_len": len(sys.stdin.read())}}))
""")
    f.chmod(f.stat().st_mode | stat.S_IEXEC)
    return f


def test_codex_bridge_contract_with_test_double(tmp_path, monkeypatch):
    f = _fake_codex(tmp_path)
    monkeypatch.setattr(codex, "binary", lambda: str(f))
    monkeypatch.delenv("JARVIS_CODEX_DEPTH", raising=False)
    r = codex.ask("audite", tmp_path, schema={"type": "object"})
    assert r.status == "OK" and r.estruturado["veredito"] == "ok"


def test_codex_not_logged_in(tmp_path, monkeypatch):
    f = _fake_codex(tmp_path, login_rc=1, login_msg="Not logged in")
    monkeypatch.setattr(codex, "binary", lambda: str(f))
    assert codex.status().status == "NAO_AUTENTICADO"


def test_codex_api_key_login_refused_without_authorization(tmp_path, monkeypatch):
    f = _fake_codex(tmp_path, login_msg="Logged in using an API key")
    monkeypatch.setattr(codex, "binary", lambda: str(f))
    monkeypatch.delenv("JARVIS_CODEX_API_AUTORIZADA", raising=False)
    assert codex.status().status == "RECUSADO"


def test_hardware_probe_and_download_gate(store):
    hw = hardware.probe()
    assert hw["nucleos"] and "ffmpeg" in hw["ferramentas"] and "disco_livre_gb" in hw
    assert not hardware.can_download(6)[0] and hardware.can_download(6, autorizado=True)[0]
    assert hardware.acquire_slot(store, "render", "a")
    assert not hardware.acquire_slot(store, "render", "b")  # renderização com concorrência 1
    hardware.release_slot(store, "render", "a")
    assert hardware.acquire_slot(store, "render", "b")


def _hook(cmd, env=None):
    return subprocess.run(  # noqa: S603 - teste do hook local
        [sys.executable, str(ROOT / ".claude/hooks/bloquear_downloads.py")],
                          input=json.dumps({"tool_input": {"command": cmd}}), capture_output=True, text=True,
                          env={**os.environ, **(env or {})}, check=False)


def test_download_hook_blocks_ytdlp():
    assert _hook("yt-dlp -f best https://example.com/v").returncode == 2
    assert _hook("python -m yt_dlp x").returncode == 2
    assert _hook("ffprobe bruto.mp4").returncode == 0
    assert _hook("yt-dlp x", {"JARVIS_YTDLP_AVULSO": "1"}).returncode == 0
    settings = json.loads((ROOT / ".claude/settings.json").read_text())
    assert settings["hooks"]["PreToolUse"][0]["matcher"] == "Bash"
