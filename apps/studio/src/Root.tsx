import {Composition, staticFile} from 'remotion';
import {ScienceShort, scienceSchema, calculateScienceMetadata} from './ScienceShort';
import {Planet3D} from './Planet3D';
import {BuracoNegro, BN_DURATION_S} from './films/buraco-negro/BuracoNegro';
import {TunelTerra, TT_FRAMES, tunelSchema} from './films/tunel-terra/TunelTerra';

const defaults = {
  title: 'O que é um buraco negro?',
  audio: staticFile('narration.wav'),
  captions: staticFile('captions.json'),
  durationInSeconds: 11,
};

export const RemotionRoot: React.FC = () => (
  <>
    {/* 9:16 — Shorts, Reels, TikTok */}
    <Composition
      id="ScienceShort"
      component={ScienceShort}
      schema={scienceSchema}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={330}
      defaultProps={defaults}
      calculateMetadata={calculateScienceMetadata}
    />
    {/* 16:9 — YouTube */}
    <Composition
      id="ScienceLandscape"
      component={ScienceShort}
      schema={scienceSchema}
      width={1920}
      height={1080}
      fps={30}
      durationInFrames={330}
      defaultProps={defaults}
      calculateMetadata={calculateScienceMetadata}
    />
    {/* Filme de ciência com direção de arte: lente gravitacional real, pós-processamento e trilha sincronizada */}
    <Composition
      id="BuracoNegro"
      component={BuracoNegro}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={Math.ceil(BN_DURATION_S * 30)}
    />
    {/* Short de 5 s: túnel pela Terra (Blender + EffectCraft + Manim + three.quarks), PT e EN */}
    <Composition id="TunelTerraPT" component={TunelTerra} schema={tunelSchema} width={1080} height={1920} fps={30} durationInFrames={TT_FRAMES} defaultProps={{lang: 'pt' as const}} />
    <Composition id="TunelTerraEN" component={TunelTerra} schema={tunelSchema} width={1080} height={1920} fps={30} durationInFrames={TT_FRAMES} defaultProps={{lang: 'en' as const}} />
    <Composition id="Planet3D" component={Planet3D} width={1080} height={1920} fps={30} durationInFrames={150} />
  </>
);
