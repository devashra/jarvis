/** Nível de áudio do microfone (0..1) via Web Audio API. No iPhone/Safari, só inicia após toque do usuário. */
export async function startMicLevel(onLevel: (level: number, bins: Uint8Array) => void): Promise<() => void> {
  const stream = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: true, noiseSuppression: true}});
  const ctx = new AudioContext();
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 256;
  ctx.createMediaStreamSource(stream).connect(analyser);
  const bins = new Uint8Array(analyser.frequencyBinCount);
  let raf = 0;
  const tick = () => {
    analyser.getByteFrequencyData(bins);
    const level = bins.reduce((a, b) => a + b, 0) / (bins.length * 255);
    onLevel(level, bins);
    raf = requestAnimationFrame(tick);
  };
  tick();
  return () => {
    cancelAnimationFrame(raf);
    stream.getTracks().forEach((t) => t.stop());
    void ctx.close();
  };
}

/** Fala usando a síntese nativa do navegador (gratuita). Voz pt-BR quando disponível. */
export function speak(text: string) {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel(); // permite interromper a resposta anterior
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'pt-BR';
  const voice = window.speechSynthesis.getVoices().find((v) => v.lang.startsWith('pt'));
  if (voice) u.voice = voice;
  window.speechSynthesis.speak(u);
}
