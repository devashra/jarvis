#!/usr/bin/env python3
"""Hook PreToolUse (Bash): impede downloads automáticos de vídeos brutos (Prompt GOD 03.C).

yt-dlp e similares ficam bloqueados no Hunter, no Roteiro e em rotinas automáticas.
Exceção: pedido avulso e explícito do Daniel, liberado só com JARVIS_YTDLP_AVULSO=1 na sessão.
Saída 2 = bloqueia a chamada e mostra o motivo ao Claude.
"""

import json
import os
import re
import sys

BLOQUEADOS = re.compile(r"\b(yt-dlp|youtube-dl|yt_dlp|gallery-dl|you-get)\b", re.I)

try:
    data = json.load(sys.stdin)
except json.JSONDecodeError:
    sys.exit(0)
cmd = (data.get("tool_input") or {}).get("command", "")
if BLOQUEADOS.search(cmd) and os.environ.get("JARVIS_YTDLP_AVULSO") != "1":
    print("Bloqueado: o JARVIS não baixa vídeos. O Daniel coloca os brutos na pasta Brutos do canal. "
          "Download avulso só com pedido explícito e JARVIS_YTDLP_AVULSO=1.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
