"""Detecção de cenas com PySceneDetect."""

from __future__ import annotations

from pathlib import Path


def detect(path: str | Path, threshold: float = 27.0) -> list[tuple[float, float]]:
    from scenedetect import ContentDetector
    from scenedetect import detect as sd_detect

    scenes = sd_detect(str(path), ContentDetector(threshold=threshold))
    return [(s.seconds, e.seconds) for s, e in scenes]
