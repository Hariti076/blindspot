import { useRef, type MouseEvent } from "react";
import { motion, useMotionValue, useReducedMotion } from "framer-motion";
import type { SiteData } from "../types";

export function Hero({ hero }: { hero: SiteData["hero"] }) {
  const reduce = useReducedMotion();
  const stage = useRef<HTMLDivElement>(null);
  const rotateX = useMotionValue(0);
  const rotateY = useMotionValue(0);

  function onMove(event: MouseEvent<HTMLDivElement>) {
    if (reduce || !stage.current || window.innerWidth < 860) return;
    const rect = stage.current.getBoundingClientRect();
    const px = (event.clientX - rect.left) / rect.width - 0.5;
    const py = (event.clientY - rect.top) / rect.height - 0.5;
    rotateY.set(px * 10);
    rotateX.set(py * -8);
  }

  function onLeave() {
    rotateX.set(0);
    rotateY.set(0);
  }

  return (
    <section className="hero wrap" aria-labelledby="hero-title">
      <div>
        <p className="kicker">Benchmark</p>
        <h1 id="hero-title">AI can build a screen. Can it see what's wrong with one?</h1>
        <p className="lede">
          Generated interfaces, one flaw at a time. The answer key is measured from the page, not from a model.
        </p>
      </div>
      <div className="stage" ref={stage} onMouseMove={onMove} onMouseLeave={onLeave}>
        <div className="phone-wrap">
          <motion.div className="phone" style={{ rotate: reduce ? 0 : -8, rotateX, rotateY }}>
            <div className="screen">
              <img src={hero.image} alt="Generated pricing screen with one measured contrast flaw" />
              {reduce ? null : (
                <motion.div
                  className="scan"
                  initial={{ top: "0%" }}
                  animate={{ top: "100%" }}
                  transition={{ duration: 1.35, ease: "easeInOut", delay: 0.25 }}
                />
              )}
            </div>
          </motion.div>
          <ul className="callouts">
            {hero.callouts.map((callout, index) => (
              <motion.li
                className="callout"
                key={callout.kicker}
                initial={reduce ? false : { opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: reduce ? 0 : 1.45 + index * 0.28, duration: reduce ? 0 : 0.35 }}
              >
                <small>{callout.kicker}</small>
                <strong>{callout.label}</strong>
              </motion.li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
