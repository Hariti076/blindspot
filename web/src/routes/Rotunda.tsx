import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState, type MutableRefObject } from "react";
import { cappedDpr, useRenderLive } from "../live";
import * as THREE from "three";
import type { Task } from "../types";

const COLS = 15;
const FLAW_HEX: Record<string, string> = {
  low_contrast: "#ff4d9a",
  misalignment: "#4c8dff",
  small_tap_target: "#c084fc",
  text_overflow: "#2dd4bf",
  none: "#3ddc97",
};

const textureCache = new Map<string, THREE.Texture>();
const pending = new Map<string, Promise<THREE.Texture>>();
const textureOrder: string[] = [];
let cacheAlive = false;
const TEXTURE_CAP = 36;

export function releaseWallTextures() {
  cacheAlive = false;
  textureCache.forEach((texture) => texture.dispose());
  textureCache.clear();
  textureOrder.length = 0;
  pending.clear();
}

function pose(index: number, offset: number, front: boolean) {
  const col = index % COLS;
  const row = Math.floor(index / COLS);
  const angle = (col - (COLS - 1) / 2) * 0.23 + offset;
  const radius = 7.6;
  const x = Math.sin(angle) * radius;
  const y = (8.5 - row) * 1.22;
  const z = Math.cos(angle) * radius - radius + 1.6;
  if (!front) return { x, y, z, rotY: -angle };
  return { x: 0, y: 0.15, z: 3.55, rotY: 0 };
}

function loadTexture(url: string) {
  const cached = textureCache.get(url);
  if (cached) return Promise.resolve(cached);
  const inflight = pending.get(url);
  if (inflight) return inflight;
  const promise = new Promise<THREE.Texture>((resolve, reject) => {
    const image = new Image();
    image.decoding = "async";
    image.onload = () => {
      const canvas = document.createElement("canvas");
      const width = 320;
      const height = Math.max(1, Math.round((image.naturalHeight / image.naturalWidth) * width));
      canvas.width = width;
      canvas.height = height;
      const context = canvas.getContext("2d");
      if (!context) {
        reject(new Error("canvas"));
        return;
      }
      context.drawImage(image, 0, 0, width, height);
      const texture = new THREE.CanvasTexture(canvas);
      texture.colorSpace = THREE.SRGBColorSpace;
      texture.needsUpdate = true;
      if (!cacheAlive) {
        texture.dispose();
        pending.delete(url);
        reject(new Error("unmounted"));
        return;
      }
      textureCache.set(url, texture);
      textureOrder.push(url);
      while (textureOrder.length > TEXTURE_CAP) {
        const oldest = textureOrder.shift();
        if (!oldest) break;
        textureCache.get(oldest)?.dispose();
        textureCache.delete(oldest);
      }
      pending.delete(url);
      resolve(texture);
    };
    image.onerror = () => {
      pending.delete(url);
      reject(new Error(url));
    };
    image.src = url;
  });
  pending.set(url, promise);
  return promise;
}

function nearest(offset: number, count: number, selected: number) {
  const scored: Array<[number, number]> = [];
  for (let index = 0; index < count; index += 1) {
    const point = pose(index, offset, false);
    const distance = point.x * point.x + point.y * point.y * 0.35 + (point.z - 3) ** 2;
    scored.push([distance, index]);
  }
  scored.sort((a, b) => a[0] - b[0]);
  const picked = scored.slice(0, 16).map((item) => item[1]);
  if (selected >= 0 && !picked.includes(selected)) picked.push(selected);
  return picked;
}

function Wall({
  tasks,
  matched,
  selected,
  onSelect,
}: {
  tasks: Task[];
  matched: boolean[];
  selected: number;
  onSelect: (index: number) => void;
}) {
  const mesh = useRef<THREE.InstancedMesh>(null);
  const offsetRef = useRef(0);
  const selectedRef = useRef(selected);
  const hoverRef = useRef(-1);
  const matchRef = useRef(matched);
  const skipClick = useRef(false);
  const posted = useRef(99);
  const pull = useRef(0);
  const [visible, setVisible] = useState<number[]>(() => nearest(0, tasks.length, selected));
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const color = useMemo(() => new THREE.Color(), []);
  selectedRef.current = selected;
  matchRef.current = matched;

  useEffect(() => {
    pull.current = 0;
    offsetRef.current = -(((selected % COLS) - (COLS - 1) / 2) * 0.23);
  }, [selected]);

  useFrame((_, delta) => {
    const cloud = mesh.current;
    if (!cloud) return;
    pull.current = Math.min(1, pull.current + delta * 2.4);
    const offset = offsetRef.current;
    const chosen = selectedRef.current;
    for (let index = 0; index < tasks.length; index += 1) {
      const amount = index === chosen ? pull.current : 0;
      const from = pose(index, offset, false);
      const to = pose(index, offset, true);
      dummy.position.set(
        from.x + (to.x - from.x) * amount,
        from.y + (to.y - from.y) * amount,
        from.z + (to.z - from.z) * amount,
      );
      dummy.rotation.set(0, from.rotY * (1 - amount), 0);
      const mobile = tasks[index].device === "mobile";
      const scale = index === chosen ? 1.28 : 1;
      dummy.scale.set((mobile ? 0.5 : 1.02) * scale, (mobile ? 1.08 : 0.64) * scale, 1);
      dummy.updateMatrix();
      cloud.setMatrixAt(index, dummy.matrix);
      const hot = index === hoverRef.current || index === chosen;
      const hex = matchRef.current[index] === false ? "#514b66" : hot ? "#f4f7fb" : (FLAW_HEX[tasks[index].flaw_type] ?? "#8ebeff");
      color.set(hex);
      cloud.setColorAt(index, color);
    }
    cloud.instanceMatrix.needsUpdate = true;
    if (cloud.instanceColor) cloud.instanceColor.needsUpdate = true;
    if (Math.abs(offset - posted.current) > 0.18) {
      posted.current = offset;
      setVisible(nearest(offset, tasks.length, chosen));
    }
  });

  return (
    <>
      <DragSurface offsetRef={offsetRef} skipClick={skipClick} />
      <instancedMesh
        ref={mesh}
        args={[undefined, undefined, tasks.length]}
        frustumCulled={false}
        onClick={(event) => {
          event.stopPropagation();
          if (skipClick.current) return;
          if (typeof event.instanceId === "number") onSelect(event.instanceId);
        }}
        onPointerMove={(event) => {
          if (typeof event.instanceId === "number") hoverRef.current = event.instanceId;
        }}
        onPointerOut={() => {
          hoverRef.current = -1;
        }}
      >
        <planeGeometry args={[1, 1]} />
        <meshBasicMaterial vertexColors toneMapped={false} transparent opacity={0.92} />
      </instancedMesh>
      {visible.map((index) => (
        <ShotPlane
          key={tasks[index].id}
          index={index}
          task={tasks[index]}
          offsetRef={offsetRef}
          selectedRef={selectedRef}
          pull={pull}
          onSelect={onSelect}
          skipClick={skipClick}
        />
      ))}
    </>
  );
}

function DragSurface({
  offsetRef,
  skipClick,
}: {
  offsetRef: MutableRefObject<number>;
  skipClick: MutableRefObject<boolean>;
}) {
  const gl = useThree((state) => state.gl);
  useEffect(() => {
    const element = gl.domElement;
    let dragging = false;
    let lastX = 0;
    let moved = 0;
    function down(event: PointerEvent) {
      dragging = true;
      lastX = event.clientX;
      moved = 0;
      skipClick.current = false;
    }
    function move(event: PointerEvent) {
      if (!dragging) return;
      const delta = event.clientX - lastX;
      lastX = event.clientX;
      moved += Math.abs(delta);
      if (moved > 6) skipClick.current = true;
      offsetRef.current -= delta * 0.0045;
    }
    function up() {
      dragging = false;
    }
    function wheel(event: WheelEvent) {
      event.preventDefault();
      offsetRef.current += Math.sign(event.deltaY) * 0.08 + event.deltaY * 0.0008;
    }
    element.addEventListener("pointerdown", down);
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    element.addEventListener("wheel", wheel, { passive: false });
    return () => {
      element.removeEventListener("pointerdown", down);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      element.removeEventListener("wheel", wheel);
    };
  }, [gl, offsetRef, skipClick]);
  return null;
}

function ShotPlane({
  index,
  task,
  offsetRef,
  selectedRef,
  pull,
  onSelect,
  skipClick,
}: {
  index: number;
  task: Task;
  offsetRef: MutableRefObject<number>;
  selectedRef: MutableRefObject<number>;
  pull: MutableRefObject<number>;
  onSelect: (index: number) => void;
  skipClick: MutableRefObject<boolean>;
}) {
  const mesh = useRef<THREE.Mesh>(null);
  const [map, setMap] = useState<THREE.Texture | null>(() => textureCache.get(task.image) ?? null);
  useEffect(() => {
    let live = true;
    void loadTexture(task.image).then((texture) => {
      if (live) setMap(texture);
    }).catch(() => undefined);
    return () => {
      live = false;
    };
  }, [task.image]);
  useFrame(() => {
    const node = mesh.current;
    if (!node) return;
    const amount = selectedRef.current === index ? pull.current : 0;
    const from = pose(index, offsetRef.current, false);
    const to = pose(index, offsetRef.current, true);
    node.position.set(
      from.x + (to.x - from.x) * amount,
      from.y + (to.y - from.y) * amount,
      from.z + (to.z - from.z) * amount + 0.05,
    );
    node.rotation.set(0, from.rotY * (1 - amount), 0);
    const mobile = task.device === "mobile";
    const scale = selectedRef.current === index ? 1.28 : 1;
    node.scale.set((mobile ? 0.5 : 1.02) * scale, (mobile ? 1.08 : 0.64) * scale, 1);
  });
  if (!map) return null;
  return (
    <mesh
      ref={mesh}
      onClick={(event) => {
        event.stopPropagation();
        if (!skipClick.current) onSelect(index);
      }}
    >
      <planeGeometry args={[1, 1]} />
      <meshBasicMaterial map={map} toneMapped={false} />
    </mesh>
  );
}

export function Rotunda({
  tasks,
  matched,
  selected,
  onSelect,
}: {
  tasks: Task[];
  matched: boolean[];
  selected: number;
  onSelect: (index: number) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const live = useRenderLive(host);
  cacheAlive = true;

  useEffect(() => {
    cacheAlive = true;
    return () => releaseWallTextures();
  }, []);

  return (
    <div className="rotunda-host" ref={host}>
      <Canvas
        camera={{ position: [0, 0.2, 8.4], fov: 42 }}
        dpr={cappedDpr()}
        frameloop={live ? "always" : "never"}
        gl={{ alpha: true, antialias: false, powerPreference: "high-performance" }}
        onCreated={({ gl }) => {
          gl.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
          gl.setClearColor(0x000000, 0);
        }}
      >
        <Wall tasks={tasks} matched={matched} selected={selected} onSelect={onSelect} />
      </Canvas>
    </div>
  );
}
