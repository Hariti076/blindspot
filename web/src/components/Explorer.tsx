import { useMemo, useState } from "react";
import { DIFFICULTY_ORDER, FLAW_LABEL, FLAW_ORDER, type SiteData, type Task } from "../types";

function formatValue(value: SiteData["tasks"][number]["measured_values"][string]): string {
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "boolean") return value ? "true" : "false";
  return String(value);
}

export function Explorer({ data }: { data: SiteData }) {
  const [flaw, setFlaw] = useState("all");
  const [difficulty, setDifficulty] = useState("all");
  const [selectedId, setSelectedId] = useState(data.tasks[0]?.id ?? "");

  const visible = useMemo(
    () =>
      data.tasks.filter(
        (task) => (flaw === "all" || task.flaw_type === flaw) && (difficulty === "all" || task.difficulty === difficulty),
      ),
    [data.tasks, flaw, difficulty],
  );
  const selected = visible.find((task) => task.id === selectedId) ?? visible[0] ?? null;

  return (
    <section className="section wrap" id="tasks" aria-labelledby="tasks-title">
      <div className="section-head">
        <p className="kicker">Tasks</p>
        <h2 id="tasks-title">{data.tasks.length} measured screens.</h2>
      </div>
      <div className="filters" role="group" aria-label="Flaw type">
        <Filter label="All flaws" pressed={flaw === "all"} onClick={() => setFlaw("all")} />
        {FLAW_ORDER.map((item) => (
          <Filter key={item} label={FLAW_LABEL[item]} pressed={flaw === item} onClick={() => setFlaw(item)} />
        ))}
      </div>
      <div className="filters" role="group" aria-label="Difficulty">
        <Filter label="All difficulties" pressed={difficulty === "all"} onClick={() => setDifficulty("all")} />
        {DIFFICULTY_ORDER.map((item) => (
          <Filter key={item} label={item} pressed={difficulty === item} onClick={() => setDifficulty(item)} />
        ))}
      </div>
      <div className="explorer">
        <ul className="grid">
          {visible.map((task) => (
            <li key={task.id}>
              <button
                className="task"
                type="button"
                aria-pressed={selected?.id === task.id}
                onClick={() => setSelectedId(task.id)}
              >
                <img src={task.thumb} alt="" loading="lazy" decoding="async" />
                <span>
                  {FLAW_LABEL[task.flaw_type]} · {task.difficulty}
                </span>
              </button>
            </li>
          ))}
        </ul>
        {selected ? <Detail task={selected} data={data} /> : <p>No tasks in this filter.</p>}
      </div>
    </section>
  );
}

function Filter({ label, pressed, onClick }: { label: string; pressed: boolean; onClick: () => void }) {
  return (
    <button type="button" aria-pressed={pressed} onClick={onClick}>
      {label}
    </button>
  );
}

function Detail({ task, data }: { task: Task; data: SiteData }) {
  const answers = data.results.answers[task.id];
  return (
    <article className="detail" aria-live="polite">
      <img src={task.thumb} alt="" />
      <h3>{FLAW_LABEL[task.flaw_type]}</h3>
      <p>{task.question}</p>
      <dl>
        <dt>Verified answer</dt>
        <dd>{String(task.answer)}</dd>
        <dt>Difficulty</dt>
        <dd>{task.difficulty}</dd>
        {Object.entries(task.measured_values)
          .filter(([key]) => key !== "flaw_type")
          .map(([key, value]) => (
            <div key={key}>
              <dt>{key}</dt>
              <dd>{formatValue(value)}</dd>
            </div>
          ))}
      </dl>
      {data.results.placeholder ? (
        <p className="tag">Placeholder. No model has answered this task.</p>
      ) : (
        <dl>
          {data.results.models.map((model) => {
            const prediction = answers?.[model];
            return (
              <div key={model}>
                <dt>{model}</dt>
                <dd>
                  {prediction ? `${prediction.raw || "—"} · ${prediction.correct ? "correct" : "miss"}` : "missing"}
                </dd>
              </div>
            );
          })}
        </dl>
      )}
    </article>
  );
}
