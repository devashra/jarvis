"""Gera material de teste 100% sintético (identificado como tal) para validar o pipeline audiovisual."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

from jarvis.media import ffmpeg, tts  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "assets" / "test"
NARRATION = (
    "Um buraco negro é uma região do espaço onde a gravidade é tão forte que nem a luz consegue escapar. "
    "Ao redor dele, o gás forma um disco brilhante que gira a velocidades enormes."
)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    narr = tts.synthesize(NARRATION, OUT / "synthetic_narration.wav")
    # Versão "ruidosa" para testar redução de ruído e normalização.
    data, sr = sf.read(narr)
    rng = np.random.default_rng(42)
    noisy = 0.3 * data + 0.03 * rng.standard_normal(len(data))
    sf.write(OUT / "synthetic_noisy.wav", noisy, sr)
    # Vídeo 16:9 sintético com 4 "cenas" de cores/padrões diferentes + narração.
    dur = ffmpeg.duration(narr)
    seg = dur / 4
    srcs = ["testsrc2", "mandelbrot", "smptebars", "life"]
    args: list[str] = []
    for s in srcs:
        extra = ":rate=0.5" if s == "life" else ""
        args += [
            "-f",
            "lavfi",
            "-t",
            f"{seg:.2f}",
            "-i",
            f"{s}=size=1920x1080:rate=30{extra}" if s != "life" else "life=size=1920x1080:rate=30:mold=10:ratio=0.1",
        ]
    args += ["-i", str(narr)]
    fc = "".join(f"[{i}:v]scale=1920:1080,setsar=1,fps=30[v{i}];" for i in range(4))
    fc += "".join(f"[v{i}]" for i in range(4)) + "concat=n=4:v=1:a=0[v]"
    ffmpeg.run(
        [
            *args,
            "-filter_complex",
            fc,
            "-map",
            "[v]",
            "-map",
            "4:a",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(OUT / "synthetic_16x9.mp4"),
        ]
    )
    print("ok", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
