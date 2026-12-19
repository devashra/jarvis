"""CLI do JARVIS.  Uso: uv run python -m jarvis.cli <comando> ...

Comandos:
  run "<pedido>"                     executa o grafo multiagente
  providers                          lista provedores e se estão configurados
  tts "<texto>" <saida.wav> [voz]    narração local (Kokoro)
  transcribe <audio> <saida.json>    transcrição + legendas (faster-whisper) e .srt
  normalize <entrada> <saida.wav>    loudness -14 LUFS
  denoise <entrada> <saida.wav>      redução de ruído
  scenes <video>                     detecção de cenas
  autoedit <video> <saida.mp4> [s]   seleção automática de cortes
  vertical <video> <saida.mp4>       reenquadramento inteligente 9:16
  thumbnail <video> "<título>" <saida.jpg>
  costs                              gasto do mês e orçamento
  ops <comando>                      comandos da Viana Enterprise (status, hunter, roteiro, validar...)
"""

from __future__ import annotations

import json
import sys


def main(argv: list[str] | None = None) -> int:
    a = argv if argv is not None else sys.argv[1:]
    if not a or a[0] in {"-h", "--help"}:
        print(__doc__)
        return 0
    cmd, args = a[0], a[1:]
    out: object
    if cmd == "ops":
        from jarvis.ops import cli_ops

        print(cli_ops.render(cli_ops.main(args)))
        return 0
    if cmd == "run":
        from jarvis.agents.graph import build_graph
        from jarvis.llm.router import ModelRouter
        from jarvis.memory.store import MemoryStore

        res = build_graph(ModelRouter(), MemoryStore()).invoke({"request": " ".join(args)})
        out = {"review": res.get("review"), "trace": res.get("trace"), "results": res.get("results")}
    elif cmd == "providers":
        from jarvis.llm import providers as P

        out = {n: {"configurado": P.is_configured(s), "gratuito": s.is_free} for n, s in P.load_specs().items()}
    elif cmd == "tts":
        from jarvis.media import tts

        out = str(tts.synthesize(args[0], args[1], args[2] if len(args) > 2 else None))
    elif cmd == "transcribe":
        from jarvis.media import transcribe

        r = transcribe.transcribe(args[0])
        out = str(transcribe.save(r, args[1]))
    elif cmd == "normalize":
        from jarvis.media import audio

        out = audio.normalize(args[0], args[1])
    elif cmd == "denoise":
        from jarvis.media import audio

        out = str(audio.denoise(args[0], args[1]))
    elif cmd == "scenes":
        from jarvis.media import scenes

        out = scenes.detect(args[0])
    elif cmd == "autoedit":
        from jarvis.media import clipping

        out = clipping.auto_edit(args[0], args[1], float(args[2]) if len(args) > 2 else 30.0)
    elif cmd == "vertical":
        from jarvis.media import reframe

        out = reframe.reframe_vertical(args[0], args[1])
    elif cmd == "thumbnail":
        from jarvis.media import thumbnail

        out = str(thumbnail.make(args[0], args[1], args[2]))
    elif cmd == "costs":
        from jarvis.cost import CostLedger

        led = CostLedger()
        out = {"gasto_mes_brl": led.spent_this_month(), "orcamento_brl": led.budget}
    else:
        print(f"comando desconhecido: {cmd}\n{__doc__}")
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
