import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
// WebGL em servidores sem GPU (necessário para @remotion/three).
Config.setChromiumOpenGlRenderer('swangle');
// Usa o Chrome já instalado quando definido (evita download do headless shell).
if (process.env.REMOTION_BROWSER) {
  Config.setBrowserExecutable(process.env.REMOTION_BROWSER);
  Config.setChromeMode('chrome-for-testing');
}
// WebGL por software (swangle) corrompe quadros com várias abas em paralelo (quadros pretos ou repetidos
// nos filmes com shader pesado). Uma aba por vez é estável: cerca de 1 s por quadro em 1080x1920.
Config.setConcurrency(1);
