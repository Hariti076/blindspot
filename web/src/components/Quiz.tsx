import { useMemo, useState } from "react";
import { ListChecks } from "lucide-react";
import { DeviceFrame, Kicker } from "../brand";
import { answersMatch, formatMeasured } from "../format";
import type { SiteData, Task } from "../types";

type Phase = "answer" | "shown" | "done";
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

export function Quiz({ data }: { data: SiteData }) {
  const [round, setRound] = useState(0);
  const picked = useMemo(() => sample(data.tasks, 5), [data.tasks, round]);
  const [index, setIndex] = useState(0);
  const [phase, setPhase] = useState<Phase>("answer");
  const [choice, setChoice] = useState("");
  const [score, setScore] = useState(0);
  const [recap, setRecap] = useState<Recap[]>([]);
  const task = picked[index];

  function restart() {
    setRound((value) => value + 1);
    setIndex(0);
    setPhase("answer");
    setChoice("");
    setScore(0);
    setRecap([]);
  }

  function check() {
    if (!task || choice.trim() === "") return;
    const correct = answersMatch(task, choice);
    setScore((value) => value + (correct ? 1 : 0));
    setRecap((items) => [
      ...items,
      { id: task.id, given: choice.trim(), expected: String(task.answer), correct },
    ]);
    setPhase("shown");
  }

  function next() {
    if (index >= picked.length - 1) {
      setPhase("done");
      return;
    }
    setIndex((value) => value + 1);
    setChoice("");
    setPhase("answer");
  }

  return (
    <section className="section" id="quiz" aria-labelledby="quiz-title">
      <div className="wrap">
        <div className="section-head">
          <Kicker icon={ListChecks}>Try it yourself</Kicker>
          <h2 id="quiz-title">Five tasks, then the score.</h2>
          <p className="lede">Answer from the screenshot. The measurement stays hidden until you check.</p>
        </div>
        {phase === "done" ? (
          <div className="glass quiz-done">
            <p className="score-main">
              {score}/5
            </p>
            <p>Your score on these 5 tasks is {score}/5 ({(score / 5).toFixed(4)}).</p>
            <p>
              On the {data.scored_tasks}-task subset,{" "}
              {data.models
                .map((model) => {
                  const summary = data.summary[model];
                  return `${model} scored ${summary.correct}/${summary.total} (${summary.accuracy.toFixed(4)})`;
                })
                .join(" and ")}
              . Those model scores are the full subset, not these five questions.
            </p>
            <div className="bars">
              <Compare label="You" fraction={`${score}/5`} width={score / 5} tone="ink" />
              {data.models.map((model, modelIndex) => {
                const summary = data.summary[model];
                return (
                  <Compare
                    key={model}
                    label={model}
                    fraction={`${summary.correct}/${summary.total}`}
                    width={summary.accuracy}
                    tone={modelIndex === 0 ? "ultra" : "coral"}
                  />
                );
              })}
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
        ) : task ? (
          <article className="glass quiz-card">
            <p className="kicker">
              Task {index + 1} of {picked.length}
            </p>
            <DeviceFrame
              src={task.image}
              width={task.width}
              height={task.height}
              alt="Generated interface screenshot"
              device={task.device}
              box={phase === "shown" && task.flaw_type !== "none" ? task.box : null}
            />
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
              <div className="reveal" aria-live="polite">
                <p>{recap[recap.length - 1]?.correct ? "Correct." : "Incorrect."}</p>
                <p>
                  <strong>Answer.</strong> {String(task.answer)}
                </p>
                <p>
                  <strong>Measurement.</strong> {formatMeasured(task)}
                </p>
                <button type="button" className="button" onClick={next}>
                  {index >= picked.length - 1 ? "See score" : "Next task"}
                </button>
              </div>
            )}
          </article>
        ) : null}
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
        <div className={fill} style={{ transform: `scaleX(${width})` }} />
      </div>
      <span className="bar-value">{fraction}</span>
    </div>
  );
}
