import { Canvas, useFrame } from "@react-three/fiber";
import { useReducedMotion } from "framer-motion";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { field } from "../fieldState";
import { cappedDpr, useRenderLive } from "../live";

function particleCount() {
  const narrow = window.innerWidth < 800;
  const cores = navigator.hardwareConcurrency || 4;
  const base = narrow ? 420 : 900;
  return Math.max(180, Math.round(base * Math.min(1, cores / 8)));
}

function Particles({ count, paused }: { count: number; paused: boolean }) {
  const points = useRef<THREE.Points>(null);
  const reduced = useRef(window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  const positions = useMemo(() => {
    const array = new Float32Array(count * 3);
    for (let index = 0; index < count; index += 1) {
      const radius = 2 + Math.random() * 9;
      const theta = Math.random() * Math.PI * 2;
      array[index * 3] = Math.cos(theta) * radius;
      array[index * 3 + 1] = (Math.random() - 0.5) * 8;
      array[index * 3 + 2] = Math.sin(theta) * radius * 0.65;
    }
    return array;
  }, [count]);
  const geometry = useMemo(() => {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    return geo;
  }, [positions]);

  useEffect(() => {
    return () => {
      geometry.dispose();
    };
  }, [geometry]);

  useFrame((state, delta) => {
    const cloud = points.current;
    if (!cloud || paused || reduced.current) return;
    const step = Math.min(delta, 0.05);
    field.hue += (field.targetHue - field.hue) * 0.05;
    field.density += (field.targetDensity - field.density) * 0.05;
    field.cameraZ += (field.targetZ - field.cameraZ) * 0.05;
    field.swirl *= Math.pow(0.08, step);
    state.camera.position.z = field.cameraZ;
    state.camera.lookAt(0, 0, 0);
    const attr = cloud.geometry.getAttribute("position");
    const xyz = attr.array as Float32Array;
    const time = state.clock.elapsedTime;
    const limit = Math.floor(count * THREE.MathUtils.clamp(field.density, 0.25, 1));
    for (let index = 0; index < limit; index += 1) {
      const i3 = index * 3;
      const x = xyz[i3];
      const y = xyz[i3 + 1];
      if (field.swirl > 0.02) {
        const angle = field.swirl * 0.22 * (0.35 + (index % 7) / 7);
        const cos = Math.cos(angle);
        const sin = Math.sin(angle);
        xyz[i3] = x * cos - y * sin;
        xyz[i3 + 1] = x * sin + y * cos;
      } else {
        xyz[i3 + 1] = y + Math.sin(time * 0.25 + index) * 0.0015;
      }
    }
    attr.needsUpdate = true;
    cloud.geometry.setDrawRange(0, limit);
    const material = cloud.material as THREE.PointsMaterial;
    const light = document.documentElement.dataset.theme !== "dark";
    material.color.setHSL(field.hue, light ? 0.55 : 0.82, light ? 0.42 : 0.66);
    material.opacity = light ? 0.45 : 0.75;
    material.size = 0.028 + field.density * 0.02;
    cloud.rotation.z = field.swirl > 0.02 ? field.swirl * 0.35 : 0;
  });

  return (
    <points ref={points} geometry={geometry} frustumCulled={false}>
      <pointsMaterial size={0.04} color="#c4b5fd" transparent opacity={0.75} depthWrite={false} sizeAttenuation />
    </points>
  );
}

function hasWebGL() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(canvas.getContext("webgl2") || canvas.getContext("webgl"));
  } catch {
    return false;
  }
}

export function Field() {
  const reduced = useReducedMotion();
  const host = useRef<HTMLDivElement>(null);
  const live = useRenderLive(host);
  const count = useMemo(() => particleCount(), []);
  const webgl = useMemo(() => hasWebGL(), []);

  if (reduced || !webgl) {
    return <div className="field field-static" aria-hidden="true" />;
  }

  return (
    <div className="field" ref={host} aria-hidden="true">
      <Canvas
        camera={{ position: [0, 0, 8.4], fov: 48 }}
        dpr={cappedDpr()}
        frameloop={live ? "always" : "never"}
        gl={{ alpha: true, antialias: false, powerPreference: "high-performance" }}
        onCreated={({ gl }) => {
          gl.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
          gl.setClearColor(0x000000, 0);
        }}
      >
        <Particles count={count} paused={!live} />
      </Canvas>
    </div>
  );
}
