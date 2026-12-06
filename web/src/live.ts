import { useEffect, useState, type RefObject } from "react";

export function useRenderLive(ref: RefObject<HTMLElement | null>) {
  const [live, setLive] = useState(true);

  useEffect(() => {
    const node = ref.current;
    let seen = true;
    const sync = () => setLive(!document.hidden && seen);
    const observer = new IntersectionObserver(([entry]) => {
      seen = entry.isIntersecting;
      sync();
    });
    if (node) observer.observe(node);
    document.addEventListener("visibilitychange", sync);
    sync();
    return () => {
      observer.disconnect();
      document.removeEventListener("visibilitychange", sync);
    };
  }, [ref]);

  return live;
}

export function cappedDpr(): [number, number] {
  return [1, Math.min(2, window.devicePixelRatio || 1)];
}
