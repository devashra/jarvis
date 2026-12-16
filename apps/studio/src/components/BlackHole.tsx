import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

/** Buraco negro procedural em SVG: disco de acreção girando + anel de fótons + lente gravitacional simulada. */
export const BlackHole: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const size = Math.min(width, height) * 0.8;
  const appear = spring({frame, fps, config: {damping: 200}, durationInFrames: 45});
  const rot = frame * 1.6;
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
      <svg width={size} height={size} viewBox="-100 -100 200 200" style={{transform: `scale(${appear})`}}>
        <defs>
          <radialGradient id="disk" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="scale(95)">
            <stop offset="0.30" stopColor="#000" stopOpacity="0" />
            <stop offset="0.38" stopColor="#fff6d0" />
            <stop offset="0.55" stopColor="#ffb347" />
            <stop offset="0.80" stopColor="#c2410c" stopOpacity="0.6" />
            <stop offset="1" stopColor="#7c2d12" stopOpacity="0" />
          </radialGradient>
          <filter id="glow"><feGaussianBlur stdDeviation="3" /></filter>
        </defs>
        {/* disco inclinado, atrás e na frente */}
        <g transform={`scale(1 0.28) rotate(${rot})`}>
          <circle r="95" fill="url(#disk)" filter="url(#glow)" />
          {new Array(24).fill(0).map((_, i) => (
            <ellipse key={i} rx={40 + i * 2.2} ry={40 + i * 2.2} fill="none" stroke="#ffd9a0" strokeOpacity={0.08} strokeDasharray="6 10" transform={`rotate(${i * 15})`} />
          ))}
        </g>
        {/* luz do disco curvada sobre o topo (lente gravitacional) */}
        <ellipse cx="0" cy="-6" rx="44" ry="40" fill="none" stroke="#ffcf7a" strokeWidth="5" opacity={0.55} filter="url(#glow)" />
        <circle r="31" fill="none" stroke="#fff3c4" strokeWidth={1.5 + Math.sin(frame / 6) * 0.5} opacity={0.9} />
        <circle r="30" fill="#000" />
        <g transform="scale(1 0.28)">
          <path d="M -95 0 A 95 95 0 0 0 95 0 L 34 0 A 34 34 0 0 1 -34 0 Z" fill="url(#disk)" opacity={interpolate(frame, [0, 30], [0, 1], {extrapolateRight: 'clamp'})} />
        </g>
      </svg>
    </AbsoluteFill>
  );
};
