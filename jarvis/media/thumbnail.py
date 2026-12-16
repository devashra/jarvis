"""Miniaturas: escolhe o quadro mais nítido e aplica título com contorno (Pillow)."""

from __future__ import annotations

from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]


def best_frame(video: str | Path, samples: int = 24):
    cap = cv2.VideoCapture(str(video))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    best, best_score = None, -1.0
    for i in range(samples):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (i + 0.5) / samples))
        ok, frame = cap.read()
        if not ok:
            continue
        score = float(cv2.Laplacian(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
        if score > best_score:
            best, best_score = frame, score
    cap.release()
    if best is None:
        raise ValueError("nenhum quadro legível")
    return Image.fromarray(cv2.cvtColor(best, cv2.COLOR_BGR2RGB))


def make(video: str | Path, title: str, out: str | Path, size: tuple[int, int] = (1280, 720)) -> Path:
    img = best_frame(video)
    img = (
        img.resize((size[0], int(img.height * size[0] / img.width))).crop((0, 0, *size))
        if img.width / img.height > size[0] / size[1]
        else img.resize(size)
    )
    draw = ImageDraw.Draw(img)
    font_path = next((f for f in FONT_CANDIDATES if Path(f).exists()), None)
    font = ImageFont.truetype(font_path, size[1] // 9) if font_path else ImageFont.load_default()
    draw.text(
        (size[0] // 2, int(size[1] * 0.82)),
        title.upper(),
        font=font,
        anchor="mm",
        fill="#FFD400",
        stroke_width=size[1] // 90,
        stroke_fill="black",
    )
    img.save(out)
    return Path(out)
