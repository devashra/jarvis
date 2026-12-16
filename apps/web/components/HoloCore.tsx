'use client';

import {Canvas, useFrame} from '@react-three/fiber';
import {useMemo, useRef} from 'react';
import * as THREE from 'three';

function Particles({level}: {level: number}) {
  const ref = useRef<THREE.Points>(null);
  const count = 2400;
  const positions = useMemo(() => {
    const p = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const phi = Math.acos(1 - (2 * (i + 0.5)) / count);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i; // esfera de Fibonacci
      p.set([Math.cos(theta) * Math.sin(phi), Math.sin(theta) * Math.sin(phi), Math.cos(phi)], i * 3);
    }
    return p;
  }, []);
  useFrame(({clock}) => {
    if (!ref.current) return;
    const t = clock.getElapsedTime();
    ref.current.rotation.y = t * 0.15;
    ref.current.rotation.x = Math.sin(t * 0.2) * 0.2;
    const s = 1 + level * 0.6 + Math.sin(t * 2) * 0.02;
    ref.current.scale.setScalar(s);
  });
  return (
    <points ref={ref}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
      </bufferGeometry>
      <pointsMaterial size={0.018} color="#38e1ff" transparent opacity={0.85} blending={THREE.AdditiveBlending} depthWrite={false} />
    </points>
  );
}

function Rings() {
  const ref = useRef<THREE.Group>(null);
  useFrame(({clock}) => {
    if (ref.current) ref.current.rotation.z = clock.getElapsedTime() * 0.4;
  });
  return (
    <group ref={ref}>
      {[1.35, 1.55, 1.8].map((r, i) => (
        <mesh key={r} rotation={[Math.PI / 2 + i * 0.3, i * 0.5, 0]}>
          <torusGeometry args={[r, 0.004, 8, 160]} />
          <meshBasicMaterial color={i === 1 ? '#ffb547' : '#0b84ff'} transparent opacity={0.6} />
        </mesh>
      ))}
    </group>
  );
}

export default function HoloCore({level = 0}: {level?: number}) {
  return (
    <div className="relative aspect-square w-full max-w-[520px]" data-testid="holo-core">
      <Canvas camera={{position: [0, 0, 5.4], fov: 50}} dpr={[1, 2]} gl={{antialias: true, alpha: true}}>
        <Particles level={level} />
        <Rings />
      </Canvas>
      <div className="pointer-events-none absolute inset-0 grid place-items-center">
        <span className="hud-title text-base">J.A.R.V.I.S.</span>
      </div>
    </div>
  );
}
