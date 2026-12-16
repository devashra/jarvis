from jarvis.media import ffmpeg, reframe

from .conftest import ASSETS, MODELS, need


@need(MODELS / "mediapipe" / "efficientdet_lite0.tflite")
@need(ASSETS / "opencv_vtest.avi")
def test_reframe_tracks_people_to_vertical(tmp):
    src = tmp / "short.mp4"
    ffmpeg.run(["-i", str(ASSETS / "opencv_vtest.avi"), "-t", "8", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src)])
    r = reframe.reframe_vertical(src, tmp / "v.mp4", 540, 960)
    assert r["detections"] > 0
    v = next(s for s in ffmpeg.probe(tmp / "v.mp4")["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (540, 960)
