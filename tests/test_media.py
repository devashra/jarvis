"""Testes reais do pipeline audiovisual com material SINTÉTICO (scripts/make_test_assets.py)."""

from jarvis.media import audio, clipping, ffmpeg, scenes, thumbnail, transcribe, tts

from .conftest import ASSETS, MODELS, need


@need(MODELS / "kokoro")
def test_tts_generates_portuguese_narration(tmp):
    out = tts.synthesize("Teste de narração do JARVIS.", tmp / "n.wav")
    assert ffmpeg.duration(out) > 1.0


@need(MODELS / "faster-whisper-small" / "model.bin")
@need(ASSETS / "synthetic_narration.wav")
def test_transcription_with_word_timestamps(tmp):
    r = transcribe.transcribe(ASSETS / "synthetic_narration.wav")
    assert "buraco negro" in r["text"].lower()
    caps = r["captions"]
    assert len(caps) > 20 and all(c["endMs"] >= c["startMs"] for c in caps)
    assert caps == sorted(caps, key=lambda c: c["startMs"])
    transcribe.save(r, tmp / "c.json")
    assert (tmp / "c.srt").read_text().startswith("1\n00:00:00")


@need(MODELS / "faster-whisper-small" / "model.bin")
@need(ASSETS / "synthetic_narration.wav")
def test_transcription_accepts_video_container(tmp):
    """Regressão: MP4 com áudio precisa ser transcrito (antes falhava no soundfile)."""
    mp4 = tmp / "v.mp4"
    ffmpeg.run(
        [
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=320x240:d=11",
            "-i",
            ffmpeg.p(ASSETS / "synthetic_narration.wav"),
            "-shortest",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            ffmpeg.p(mp4),
        ]
    )
    assert "buraco negro" in transcribe.transcribe(mp4)["text"].lower()


@need(ASSETS / "synthetic_noisy.wav")
def test_denoise_and_loudness_normalization(tmp):
    before = audio.snr_estimate(ASSETS / "synthetic_noisy.wav")
    audio.denoise(ASSETS / "synthetic_noisy.wav", tmp / "d.wav")
    assert audio.snr_estimate(tmp / "d.wav") > before + 3
    r = audio.normalize(tmp / "d.wav", tmp / "n.wav", target_lufs=-14)
    assert abs(r["after_lufs"] - (-14)) < 1.5


@need(ASSETS / "synthetic_16x9.mp4")
def test_scene_detection_and_auto_edit(tmp):
    sc = scenes.detect(ASSETS / "synthetic_16x9.mp4")
    assert len(sc) == 4
    r = clipping.auto_edit(ASSETS / "synthetic_16x9.mp4", tmp / "edit.mp4", target_s=5)
    assert 4 <= r["duration"] <= 8


@need(ASSETS / "synthetic_16x9.mp4")
def test_thumbnail(tmp):
    from PIL import Image

    p = thumbnail.make(ASSETS / "synthetic_16x9.mp4", "Teste", tmp / "t.jpg")
    assert Image.open(p).size == (1280, 720)
