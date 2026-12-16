"""Reenquadramento inteligente 16:9 -> 9:16 seguindo rostos/objetos (MediaPipe), com suavização.

Se nenhum rosto/objeto for encontrado em um quadro, mantém a última posição (ou o centro).
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from jarvis.config import settings
from jarvis.media import ffmpeg


def _detector():
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    face = vision.FaceDetector.create_from_options(
        vision.FaceDetectorOptions(
            base_options=BaseOptions(
                model_asset_path=str(settings.models_dir / "mediapipe/blaze_face_short_range.tflite")
            ),
            min_detection_confidence=0.5,
        )
    )
    obj = vision.ObjectDetector.create_from_options(
        vision.ObjectDetectorOptions(
            base_options=BaseOptions(model_asset_path=str(settings.models_dir / "mediapipe/efficientdet_lite0.tflite")),
            score_threshold=0.4,
            max_results=3,
        )
    )

    def find_x(frame_bgr: np.ndarray) -> float | None:
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
        dets = face.detect(img).detections or obj.detect(img).detections
        if not dets:
            return None
        b = max(dets, key=lambda d: d.bounding_box.width * d.bounding_box.height).bounding_box
        return b.origin_x + b.width / 2

    def close() -> None:
        face.close()
        obj.close()

    return find_x, close


def track_centers(video: str | Path, sample_every: int = 5, smooth: float = 0.15) -> tuple[list[float], dict]:
    cap = cv2.VideoCapture(str(video))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    find_x, close = _detector()
    centers, cur, i, hits = [], w / 2, 0, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if i % sample_every == 0:
            x = find_x(frame)
            if x is not None:
                hits += 1
                cur = cur + smooth * (x - cur)  # suavização exponencial (evita "tremor" da câmera)
        centers.append(cur)
        i += 1
    cap.release()
    close()
    return centers, {"width": w, "height": h, "fps": fps, "frames": i, "detections": hits}


def reframe_vertical(video: str | Path, out: str | Path, out_w: int = 1080, out_h: int = 1920) -> dict:
    centers, meta = track_centers(video)
    w, h = meta["width"], meta["height"]
    crop_w = min(w, int(h * out_w / out_h)) & ~1
    tmp = Path(out).with_suffix(".noaudio.mp4")
    cap = cv2.VideoCapture(str(video))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")  # type: ignore[attr-defined]
    writer = cv2.VideoWriter(str(tmp), fourcc, meta["fps"], (out_w, out_h))
    for cx in centers:
        ok, frame = cap.read()
        if not ok:
            break
        x0 = int(np.clip(cx - crop_w / 2, 0, w - crop_w))
        writer.write(cv2.resize(frame[:, x0 : x0 + crop_w], (out_w, out_h), interpolation=cv2.INTER_AREA))
    cap.release()
    writer.release()
    has_audio = any(s["codec_type"] == "audio" for s in ffmpeg.probe(video)["streams"])
    if has_audio:
        ffmpeg.run(
            [
                "-i",
                str(tmp),
                "-i",
                str(video),
                "-map",
                "0:v",
                "-map",
                "1:a?",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-shortest",
                str(out),
            ]
        )
    else:
        ffmpeg.run(
            ["-i", str(tmp), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(out)]
        )
    tmp.unlink()
    return {**meta, "crop_width": crop_w, "output": str(out)}
