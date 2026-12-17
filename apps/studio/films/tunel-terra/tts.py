import sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro("models/kokoro/kokoro-v1.0.onnx", "models/kokoro/voices-v1.0.bin")
def trim(x, thr=0.01):
    i = np.where(np.abs(x) > thr)[0]; return x[max(0, i[0]-200): i[-1]+1200]
for name, text, voice, lang, speed in [
    ("pt", "Pule num túnel que atravessa a Terra, e você sai do outro lado em trinta e oito minutos.", "pm_alex", "pt-br", 1.25),
    ("pt_b", "Caia num túnel que atravessa a Terra: você sai do outro lado em trinta e oito minutos.", "pm_alex", "pt-br", 1.22),
    ("en", "Jump into a tunnel through the Earth, and you'd pop out the other side in thirty-eight minutes.", "am_michael", "en-us", 1.2),
    ("en_b", "Fall through a tunnel across the Earth, and you'd come out the other side in thirty-eight minutes.", "am_onyx", "en-us", 1.18),
]:
    s, sr = k.create(text, voice=voice, speed=speed, lang=lang)
    s = trim(s)
    sf.write(f"/home/user/film/audio/{name}.wav", s, sr)
    print(name, round(len(s)/sr, 2))
