import {AbsoluteFill, random, useCurrentFrame, useVideoConfig} from 'remotion';

export const Starfield: React.FC<{count?: number}> = ({count = 260}) => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at center, #0b1030 0%, #000 70%)'}}>
      <svg width={width} height={height}>
        {new Array(count).fill(0).map((_, i) => {
          const depth = random(`d${i}`) * 0.9 + 0.1;
          const x = (random(`x${i}`) * width + frame * depth * 1.5) % width;
          const y = random(`y${i}`) * height;
          const twinkle = 0.5 + 0.5 * Math.sin(frame / (8 + depth * 10) + i);
          return <circle key={i} cx={x} cy={y} r={depth * 2.2} fill="white" opacity={0.3 + 0.7 * twinkle * depth} />;
        })}
      </svg>
    </AbsoluteFill>
  );
};
