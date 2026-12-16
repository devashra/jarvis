import {Composition, staticFile} from 'remotion';
import {ScienceShort, scienceSchema, calculateScienceMetadata} from './ScienceShort';
import {Planet3D} from './Planet3D';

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
    <Composition id="Planet3D" component={Planet3D} width={1080} height={1920} fps={30} durationInFrames={150} />
  </>
);
