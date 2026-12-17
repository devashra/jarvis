import json, sys, numpy as np, soundfile as sf
from pathlib import Path
from kokoro_onnx import Kokoro
proj = sys.argv[1]
k = Kokoro(str(Path(__file__).resolve().parents[4] / 'models/kokoro') + '/kokoro-v1.0.onnx', str(Path(__file__).resolve().parents[4] / 'models/kokoro') + '/voices-v1.0.bin')
lines = json.load(open(f'{proj}/roteiro.json'))['lines']
out = []
for i, t in enumerate(lines):
    s, sr = k.create(t, voice='pm_alex', speed=1.0, lang='pt-br')
    # trim silence
    a = np.abs(s); thr = 0.01; idx = np.where(a > thr)[0]
    s = s[max(0, idx[0]-400): idx[-1]+1200]
    sf.write(f'{proj}/audio/l{i:02d}.wav', s, sr)
    out.append(len(s)/sr); print(i, round(len(s)/sr, 2), sr)
print('total', round(sum(out), 2))
