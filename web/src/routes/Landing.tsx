import { animate, useReducedMotion } from "framer-motion";
import gsap from "gsap";
import Lenis from "lenis";
import { ChartColumn, EyeOff, LayoutGrid, ListChecks, Mail, MoveHorizontal, Pointer, Workflow } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";
import { Shot } from "../components/Shot";
import { useSite } from "../data";

function clamp(value: number) {
  return Math.min(1, Math.max(0, value));
}

function CountUp({ value }: { value: number }) {
  const [shown, setShown] = useState(0);
  const reduced = useReducedMotion();
  useEffect(() => {
    if (reduced) {
      setShown(value);
      return;
    }
    const controls = animate(0, value, {
      duration: 1.15,
      ease: "easeOut",
      onUpdate: (latest) => setShown(Math.round(latest)),
    });
    return () => controls.stop();
  }, [reduced, value]);
  return <span className="stat-num">{shown}</span>;
}

export function Landing({ theme }: { theme: "light" | "dark" }) {
  const data = useSite();
  const reduced = useReducedMotion();
  const wrapRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const lenisRef = useRef<Lenis | null>(null);
  const task = data.tasks.find((item) => item.id === data.example.id);
  const [ask, setAsk] = useState(reduced ? 1 : 0);
  const [cardsOn, setCardsOn] = useState(Boolean(reduced));
  const [ratioText, setRatioText] = useState(reduced ? data.example.ratio.toFixed(4) : "0.0000");
  const question = task?.question ?? "";
  const typed = question.slice(0, Math.round(question.length * ask));
  const gemini = data.summary["gemini-2.5-flash"];
  const gemma = data.summary["gemma3:4b"];
  const fail = data.example.ratio < 4.5;

  useEffect(() => {
    if (reduced) {
      setRatioText(data.example.ratio.toFixed(4));
      setAsk(1);
      setCardsOn(true);
      return;
    }
    const controls = animate(0, data.example.ratio, {
      duration: 1.3,
      ease: "easeOut",
      onUpdate: (latest) => setRatioText(latest.toFixed(4)),
      onComplete: () => setRatioText(data.example.ratio.toFixed(4)),
    });
    return () => controls.stop();
  }, [data.example.ratio, reduced]);

  useEffect(() => {
    const stage = stageRef.current;
    const wrapper = wrapRef.current;
    const content = contentRef.current;
    if (!stage || reduced) {
      stage?.style.setProperty("--asm", "1");
      stage?.style.setProperty("--hero", "1");
      stage?.style.setProperty("--ask", "1");
      stage?.style.setProperty("--models", "1");
      stage?.style.setProperty("--verdict", "1");
      stage?.style.setProperty("--cards", "1");
      return;
    }
    if (!wrapper || !content) return;
    const proxy = { p: 0 };
    const apply = (progress: number) => {
      const asm = clamp(progress / 0.16);
      const askAmount = clamp((progress - 0.2) / 0.24);
      stage.style.setProperty("--asm", String(asm));
      stage.style.setProperty("--hero", String(1 - clamp((progress - 0.72) / 0.12)));
      stage.style.setProperty("--ask", String(askAmount));
      stage.style.setProperty("--models", String(clamp((progress - 0.46) / 0.14)));
      stage.style.setProperty("--verdict", String(clamp((progress - 0.62) / 0.1)));
      stage.style.setProperty("--cards", String(clamp((progress - 0.78) / 0.18)));
      setAsk(askAmount);
      setCardsOn(progress > 0.84);
    };
    const tween = gsap.to(proxy, {
      p: 1,
      duration: 1,
      ease: "none",
      paused: true,
      onUpdate: () => apply(proxy.p),
    });
    apply(0);
    const lenis = new Lenis({
      wrapper,
      content,
      eventsTarget: wrapper.parentElement ?? wrapper,
      autoRaf: true,
    });
    lenisRef.current = lenis;
    const onScroll = () => {
      tween.progress(lenis.progress);
    };
    lenis.on("scroll", onScroll);
    return () => {
      tween.kill();
      lenis.destroy();
      lenisRef.current = null;
    };
  }, [reduced]);

  const box = data.example.box;
  const stats = [
    [data.screenshots, "screenshots"],
    [data.validation_failed, "validation failures"],
    [data.flaw_types, "flaw types"],
    [data.scored_tasks, "scored tasks"],
  ] as const;

  return (
    <section className={`screen landing${reduced ? " is-static" : ""}`} aria-labelledby="hero-title" data-theme={theme}>
      <div className="scrub" ref={wrapRef}>
        <div className="scrub-space" ref={contentRef} />
      </div>
      <div className="pin" ref={stageRef}>
        <div className="landing-hero">
          <div className="landing-copy">
            <p className="kicker">Benchmark</p>
            <h1 id="hero-title">Can an AI that builds a screen also see what's wrong with one?</h1>
            <p className="lede">Measured from the live page, never written by a model.</p>
            <p className="why-inline">
              Models now generate interfaces. A generated screen can still hide a price, clip an email address, shift a
              card out of its row, or ship a control smaller than a thumb. Judging screenshots by asking another model
              to look at them is circular. Blindspot grades them by measurement instead.
            </p>
            <ul className="harms-inline">
              <li>
                <EyeOff size={15} aria-hidden="true" /> A hidden price
              </li>
              <li>
                <Mail size={15} aria-hidden="true" /> A clipped email address
              </li>
              <li>
                <MoveHorizontal size={15} aria-hidden="true" /> A card shifted out of its row
              </li>
              <li>
                <Pointer size={15} aria-hidden="true" /> A control smaller than a thumb
              </li>
            </ul>
            <div className="actions">
              <Link className="button button-solid" to="/explorer">
                Explorer
              </Link>
              <Link className="button" to="/results">
                Results
              </Link>
              {reduced ? null : (
                <button
                  type="button"
                  className="button"
                  onClick={() => lenisRef.current?.scrollTo(lenisRef.current.limit, { duration: 6 })}
                >
                  Play session
                </button>
              )}
            </div>
            <dl className="stats">
              {stats.map(([value, label]) => (
                <div className="stat glass" key={label}>
                  <dt>{label}</dt>
                  <dd>
                    <CountUp value={value} />
                  </dd>
                </div>
              ))}
            </dl>
          </div>
          <figure className="device device-phone landing-frame">
            <div className="device-bar" aria-hidden="true">
              <span className="device-island" />
            </div>
            <div className="device-screen">
              <Shot
                src={data.example.image}
                width={data.example.width}
                height={data.example.height}
                alt={`Pricing screenshot ${data.example.id}`}
                fill
                box={null}
              />
              {box ? (
                <svg className="draw-box" viewBox={`0 0 ${data.example.width} ${data.example.height}`} aria-hidden="true">
                  <rect x={box.x} y={box.y} width={box.width} height={box.height} />
                </svg>
              ) : null}
              <span className="ratio-tip" style={box ? { left: `${((box.x + box.width) / data.example.width) * 100}%`, top: `${(box.y / data.example.height) * 100}%` } : undefined}>
                {ratioText}:1
              </span>
            </div>
          </figure>
        </div>
        <div className={`landing-session glass${ask > 0.15 ? " is-live" : ""}`}>
          <p className="kicker">Session</p>
          <p className="typed" aria-label={question}>
            {typed}
            <span className="caret" aria-hidden="true" />
          </p>
          {task?.options ? (
            <ul className="session-options">
              {task.options.map((option) => (
                <li key={option}>{option}</li>
              ))}
            </ul>
          ) : null}
          <div className="session-models">
            <p>60-task subset, not this page.</p>
            {gemini ? (
              <p className="mono-line">
                gemini-2.5-flash {gemini.correct}/{gemini.total}
              </p>
            ) : null}
            {gemma ? (
              <p className="mono-line">
                gemma3:4b {gemma.correct}/{gemma.total}
              </p>
            ) : null}
          </div>
          <div className="session-verdict">
            <p className="mono-line">
              {data.example.ratio.toFixed(4)}:1 · {fail ? "Fail" : "Pass"}
            </p>
            <p>
              {data.example.target_text} · rgb({data.example.fg.join(", ")}) on rgb({data.example.bg.join(", ")})
            </p>
            {task ? <p>Answer. {String(task.answer)}</p> : null}
          </div>
        </div>
        <div className={`landing-cards${cardsOn ? " is-live" : ""}`}>
          <Link className="glass jump-card" to="/pipeline">
            <Workflow aria-hidden="true" />
            <h2>Pipeline</h2>
            <p>Five layers, from a legal page to a measured verdict.</p>
          </Link>
          <Link className="glass jump-card" to="/explorer">
            <LayoutGrid aria-hidden="true" />
            <h2>Explorer</h2>
            <p>{data.screenshots} screens on a curved wall. Measurement stays hidden until you reveal it.</p>
          </Link>
          <Link className="glass jump-card" to="/play">
            <ListChecks aria-hidden="true" />
            <h2>Play</h2>
            <p>Five tasks, then your score beside the {data.scored_tasks}-task subset.</p>
          </Link>
          <Link className="glass jump-card" to="/results">
            <ChartColumn aria-hidden="true" />
            <h2>Results</h2>
            <p>
              {gemini ? `gemini-2.5-flash ${gemini.correct}/${gemini.total}` : "Gemini"}
              {gemma ? `, gemma3:4b ${gemma.correct}/${gemma.total}` : ""}.
            </p>
          </Link>
        </div>
      </div>
    </section>
  );
}
