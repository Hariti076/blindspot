import { useEffect, useMemo, useState } from "react";
import { useReducedMotion } from "framer-motion";
import { CircleCheck } from "lucide-react";
import { DeviceFrame } from "../brand";
import { useSite } from "../data";
import { answersMatch, formatMeasured } from "../format";
import type { Task } from "../types";

const STEPS = ["Looking at the layout", "Checking contrast", "Comparing to the rule"] as const;

type Recap = { id: string; given: string; expected: string; correct: boolean };

function sample(tasks: Task[], count: number): Task[] {
  const copy = [...tasks];
  for (let index = copy.length - 1; index > 0; index -= 1) {
    const swap = Math.floor(Math.random() * (index + 1));
    const current = copy[index];
    copy[index] = copy[swap];
    copy[swap] = current;
  }
  return copy.slice(0, count);
}

function Confetti() {
  return (
    <div className="confetti" aria-hidden="true">
      {Array.from({ length: 18 }, (_, index) => (
        <i key={index} style={{ left: `${(index * 53) % 100}%`, animationDelay: `${index * 0.03}s` }} />
      ))}
    </div>
  );
}

function Ring({ fraction }: { fraction: number }) {
  const radius = 42;
  const length = 2 * Math.PI * radius;
  return (
    <svg className="score-ring" viewBox="0 0 100 100" aria-hidden="true">
      <circle cx="50" cy="50" r={radius} className="ring-track" />
      <circle
        cx="50"
        cy="50"
        r={radius}
        className="ring-value"
        style={{ strokeDasharray: length, strokeDashoffset: length * (1 - fraction) }}
      />
    </svg>
  );
}

export function PlayRoute() {
  const data = useSite();
  const reduced = useReducedMotion();
  const [round, setRound] = useState(0);
  const picked = useMemo(() => sample(data.tasks, 5), [data.tasks, round]);
  const [index, setIndex] = useState(0);
  const [phase, setPhase] = useState<"answer" | "shown" | "done">("answer");
  const [choice, setChoice] = useState("");
  const [score, setScore] = useState(0);
  const [recap, setRecap] = useState<Recap[]>([]);
  const [landed, setLanded] = useState(0);
  const [wordsOut, setWordsOut] = useState(0);
  const [shake, setShake] = useState(false);
  const task = picked[index];
  const last = recap[recap.length - 1];
  const verdict =
    phase === "shown" && task && last
      ? `${last.correct ? "Correct." : "Incorrect."} Answer ${last.expected}. ${formatMeasured(task)}`
      : "";
  const words = verdict.split(/\s+/).filter(Boolean);
  const gemini = data.summary["gemini-2.5-flash"];
  const gemma = data.summary["gemma3:4b"];

  useEffect(() => {
    if (phase !== "shown") return;
    if (reduced) {
      setLanded(STEPS.length);
      setWordsOut(words.length);
      return;
    }
    setLanded(0);
    setWordsOut(0);
    let wordTimer = 0;
    let step = 0;
    const stepTimer = window.setInterval(() => {
      step += 1;
      setLanded(step);
      if (step < STEPS.length) return;
      window.clearInterval(stepTimer);
      wordTimer = window.setInterval(() => {
        setWordsOut((count) => {
          if (count >= words.length) {
            window.clearInterval(wordTimer);
            return count;
          }
          return count + 1;
        });
      }, 70);
    }, 420);
    return () => {
      window.clearInterval(stepTimer);
      window.clearInterval(wordTimer);
    };
  }, [phase, reduced, task?.id, verdict, words.length]);

  function check() {
    if (!task || choice.trim() === "") return;
    const correct = answersMatch(task, choice);
    setScore((value) => value + (correct ? 1 : 0));
    setRecap((items) => [...items, { id: task.id, given: choice.trim(), expected: String(task.answer), correct }]);
    setShake(!correct && !reduced);
    setPhase("shown");
    if (!correct && !reduced) window.setTimeout(() => setShake(false), 450);
  }

  function next() {
    setShake(false);
    if (index >= picked.length - 1) {
      setPhase("done");
      return;
    }
    setIndex((value) => value + 1);
    setChoice("");
    setPhase("answer");
    setLanded(0);
    setWordsOut(0);
  }

  function restart() {
    setRound((value) => value + 1);
    setIndex(0);
    setPhase("answer");
    setChoice("");
    setScore(0);
    setRecap([]);
    setLanded(0);
    setWordsOut(0);
  }

  if (phase === "done") {
    return (
      <section className="screen play play-done" aria-labelledby="play-title">
        <div className="glass play-score">
          <h1 id="play-title">Five tasks, then the score.</h1>
          <div className="ring-wrap">
            <Ring fraction={score / 5} />
            <p className="score-main">
              {score}/5
            </p>
          </div>
          <p>
            Your score on these 5 tasks is {score}/5 ({(score / 5).toFixed(4)}).
          </p>
          <p>
            On the {data.scored_tasks}-task subset, gemini-2.5-flash scored {gemini.correct}/{gemini.total} (
            {gemini.accuracy.toFixed(4)}) and gemma3:4b scored {gemma.correct}/{gemma.total} ({gemma.accuracy.toFixed(4)}).
            Those model scores are the full subset, not these five questions.
          </p>
          <div className="bars">
            <Compare label="You" fraction={`${score}/5`} width={score / 5} tone="ink" />
            <Compare label="gemini-2.5-flash" fraction={`${gemini.correct}/${gemini.total}`} width={gemini.accuracy} tone="ultra" />
            <Compare label="gemma3:4b" fraction={`${gemma.correct}/${gemma.total}`} width={gemma.accuracy} tone="coral" />
          </div>
          <ol className="recap">
            {recap.map((item, itemIndex) => (
              <li key={item.id}>
                {itemIndex + 1}. {item.correct ? "Correct" : "Incorrect"}. You said {item.given}. Answer {item.expected}.
              </li>
            ))}
          </ol>
          <button type="button" className="button button-solid" onClick={restart}>
            Try five more
          </button>
        </div>
      </section>
    );
  }

  if (!task) return null;
  const box = phase === "shown" && task.flaw_type !== "none" ? task.box : null;

  return (
    <section className="screen play" aria-labelledby="play-title">
      <div className="play-shot">
        <p className="kicker">
          Task {index + 1} of {picked.length}
        </p>
        <DeviceFrame
          src={task.image}
          width={task.width}
          height={task.height}
          alt="Generated interface screenshot"
          device={task.device}
          box={box}
        />
      </div>
      <div className={`play-panel glass${shake ? " shake" : ""}`}>
        {last?.correct && phase === "shown" && !reduced ? <Confetti /> : null}
        <h1 id="play-title">Five tasks, then the score.</h1>
        <p className="lede">Answer from the screenshot. The measurement stays hidden until you check.</p>
        <p className="question" id="quiz-question">
          {task.question}
        </p>
        {task.options ? (
          <div className="choices" role="group" aria-labelledby="quiz-question">
            {task.options.map((option) => (
              <button
                key={option}
                type="button"
                className="choice"
                aria-pressed={choice === option}
                disabled={phase === "shown"}
                onClick={() => setChoice(option)}
              >
                {option}
              </button>
            ))}
          </div>
        ) : (
          <label className="count-field" htmlFor="quiz-count">
            Your count
            <input
              id="quiz-count"
              value={choice}
              inputMode="numeric"
              disabled={phase === "shown"}
              onChange={(event) => setChoice(event.target.value)}
            />
          </label>
        )}
        {phase === "answer" ? (
          <button type="button" className="button button-solid" disabled={choice.trim() === ""} onClick={check}>
            Check answer
          </button>
        ) : (
          <div className="think-block" aria-live="polite">
            <ol className="think">
              {STEPS.map((step, stepIndex) => (
                <li key={step} className={stepIndex < landed ? "in" : ""}>
                  {step}
                </li>
              ))}
            </ol>
            <p className="verdict-stream">
              {last?.correct ? <CircleCheck className="verdict-check" size={18} aria-hidden="true" /> : null}
              {words.map((word, wordIndex) => (
                <span key={`${word}-${wordIndex}`} className={wordIndex < wordsOut ? "word in" : "word"}>
                  {word}{" "}
                </span>
              ))}
            </p>
            <button type="button" className="button" onClick={next}>
              {index >= picked.length - 1 ? "See score" : "Next task"}
            </button>
          </div>
        )}
      </div>
    </section>
  );
}

function Compare({
  label,
  fraction,
  width,
  tone,
}: {
  label: string;
  fraction: string;
  width: number;
  tone: "ink" | "ultra" | "coral";
}) {
  const fill = tone === "coral" ? "fill fill-coral" : tone === "ink" ? "fill fill-ink" : "fill";
  return (
    <div className="bar-row">
      <span>{label}</span>
      <div className="track">
        <div className={`grow ${fill}`} style={{ width: `${Math.max(0, Math.min(1, width)) * 100}%` }} />
      </div>
      <span className="bar-value">{fraction}</span>
    </div>
  );
}
