import {ThreeCanvas} from '@remotion/three';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';

/** Cena 3D (Three.js via React Three Fiber): planeta com anéis, iluminação e câmera animada. */
export const Planet3D: React.FC = () => {
  const frame = useCurrentFrame();
  const {width, height, durationInFrames} = useVideoConfig();
  const t = frame / 30;
  const camZ = interpolate(frame, [0, durationInFrames], [9, 6]);
  return (
    <AbsoluteFill style={{backgroundColor: '#02030a'}}>
      <ThreeCanvas width={width} height={height} camera={{position: [0, 1.2, camZ], fov: 50}}>
        <ambientLight intensity={0.15} />
        <directionalLight position={[5, 3, 5]} intensity={2.2} color="#fff4e0" />
        <pointLight position={[-6, -2, -4]} intensity={30} color="#3b82f6" />
        <group rotation={[0.35, t * 0.6, 0]}>
          <mesh>
            <sphereGeometry args={[1.6, 96, 96]} />
            <meshStandardMaterial color="#d6a96b" roughness={0.85} metalness={0.05} />
          </mesh>
          <mesh rotation={[Math.PI / 2.2, 0, 0]}>
            <ringGeometry args={[2.1, 3.3, 128]} />
            <meshStandardMaterial color="#e8d5b0" side={2} transparent opacity={0.65} />
          </mesh>
        </group>
        {new Array(12).fill(0).map((_, i) => (
          <mesh key={i} position={[Math.cos(t * 0.8 + i) * (4 + (i % 3)), Math.sin(i) * 1.5, Math.sin(t * 0.8 + i) * (4 + (i % 3))]}>
            <sphereGeometry args={[0.06 + (i % 4) * 0.03, 16, 16]} />
            <meshStandardMaterial color="#9ca3af" />
          </mesh>
        ))}
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
