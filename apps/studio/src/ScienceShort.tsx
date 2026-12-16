import {AbsoluteFill, Audio, CalculateMetadataFunction, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {z} from 'zod';
import {Starfield} from './components/Starfield';
import {BlackHole} from './components/BlackHole';
import {Captions} from './components/Captions';

export const scienceSchema = z.object({
  title: z.string(),
  audio: z.string(),
  captions: z.string(),
  durationInSeconds: z.number().positive(),
});

type Props = z.infer<typeof scienceSchema>;

export const calculateScienceMetadata: CalculateMetadataFunction<Props> = ({props}) => ({
  durationInFrames: Math.ceil(props.durationInSeconds * 30),
});

const Title: React.FC<{text: string}> = ({text}) => {
  const frame = useCurrentFrame();
  const {fps, width} = useVideoConfig();
  const s = spring({frame, fps, config: {damping: 14}});
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <h1
        style={{
          color: 'white',
          fontFamily: 'Montserrat, Inter, Arial, sans-serif',
          fontSize: width * 0.085,
          fontWeight: 900,
          textAlign: 'center',
          maxWidth: '85%',
          letterSpacing: interpolate(s, [0, 1], [20, 0]),
          opacity: s,
          transform: `translateY(${interpolate(s, [0, 1], [60, 0])}px)`,
          textShadow: '0 0 40px #38bdf8',
        }}
      >
        {text}
      </h1>
    </AbsoluteFill>
  );
};

export const ScienceShort: React.FC<Props> = ({title, audio, captions}) => {
  const {durationInFrames} = useVideoConfig();
  const intro = 45;
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <Starfield />
      <TransitionSeries>
        <TransitionSeries.Sequence durationInFrames={intro + 15}>
          <Title text={title} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({durationInFrames: 15})} />
        <TransitionSeries.Sequence durationInFrames={Math.max(1, durationInFrames - intro)}>
          <BlackHole />
        </TransitionSeries.Sequence>
      </TransitionSeries>
      <Sequence from={intro}>
        <Audio src={audio} />
        <Captions src={captions} />
      </Sequence>
    </AbsoluteFill>
  );
};
