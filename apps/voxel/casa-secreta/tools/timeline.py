import json, sys, soundfile as sf, re
proj=sys.argv[1]
L=json.load(open(f'{proj}/roteiro.json'))['lines']
gap_after={2:2.2,3:3.0,6:1.6,7:0.9,8:1.6,9:1.4,11:1.8,13:1.4,15:2.2}
t=0.9; lines=[]
from faster_whisper import WhisperModel
m=WhisperModel('small',device='cpu',compute_type='int8')
for i,txt in enumerate(L):
    wav=f'{proj}/audio/l{i:02d}.wav'; d=sf.info(wav).duration
    import numpy as np
    from scipy.signal import resample_poly
    a,sr=sf.read(wav,dtype='float32'); a=resample_poly(a,2,3).astype('float32')
    segs,_=m.transcribe(a,language='pt',word_timestamps=True,initial_prompt=txt)
    ws=[w for s in segs for w in s.words]
    toks=txt.split()
    # map script tokens to whisper words by order; fallback proportional
    words=[]
    if len(ws)==len(toks):
        for tok,w in zip(toks,ws): words.append([tok,round(t+w.start,3),round(t+w.end,3)])
    else:
        tot=sum(len(x) for x in toks); acc=0
        for tok in toks:
            s=t+d*acc/tot; acc+=len(tok); words.append([tok,round(s,3),round(t+d*acc/tot,3)])
        print('proporcional', i, len(ws), len(toks))
    lines.append({'i':i,'text':txt,'start':round(t,3),'end':round(t+d,3),'words':words})
    t+=d+gap_after.get(i,0.45)
end_voice=t
total=t+1.4+3.6
json.dump({'lines':lines,'outro':round(end_voice,3),'duration':round(total,3)},open(f'{proj}/timeline.json','w'),ensure_ascii=False,indent=1)
for l in lines: print(l['i'],l['start'],l['end'])
print('total',total)
