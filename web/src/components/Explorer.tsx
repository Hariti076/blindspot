import { useEffect, useMemo, useRef, useState } from "react";
import { LayoutGrid } from "lucide-react";
import { DeviceFrame, FlawIcon, Kicker } from "../brand";
import { formatMeasured } from "../format";
import { DIFFICULTY_ORDER, FLAW_LABEL, FLAW_ORDER, type Task } from "../types";

const PAGE_SIZE = 12;

function Filter({
  label,
  pressed,
  onClick,
  flaw,
}: {
  label: string;
  pressed: boolean;
  onClick: () => void;
  flaw?: string;
}) {
  return (
    <button type="button" aria-pressed={pressed} onClick={onClick}>
      {flaw ? <FlawIcon type={flaw} /> : null}
      {label}
    </button>
  );
}

export function Explorer({ tasks }: { tasks: Task[] }) {
  const [flaw, setFlaw] = useState("all");
  const [difficulty, setDifficulty] = useState("all");
  const [device, setDevice] = useState("all");
  const [page, setPage] = useState(0);
  const [openId, setOpenId] = useState<string | null>(null);
  const dialogRef = useRef<HTMLDialogElement>(null);

  const visible = useMemo(
    () =>
      tasks.filter(
        (task) =>
          (flaw === "all" || task.flaw_type === flaw) &&
          (difficulty === "all" || task.difficulty === difficulty) &&
          (device === "all" || task.device === device),
      ),
    [tasks, flaw, difficulty, device],
  );
  const pageCount = Math.max(1, Math.ceil(visible.length / PAGE_SIZE));
  const safePage = Math.min(page, pageCount - 1);
  const slice = visible.slice(safePage * PAGE_SIZE, safePage * PAGE_SIZE + PAGE_SIZE);
  const openTask = tasks.find((task) => task.id === openId) ?? null;

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (openId && !dialog.open) dialog.showModal();
    if (!openId && dialog.open) dialog.close();
  }, [openId]);

  function setFilter(kind: "flaw" | "difficulty" | "device", value: string) {
    setPage(0);
    if (kind === "flaw") setFlaw(value);
    if (kind === "difficulty") setDifficulty(value);
    if (kind === "device") setDevice(value);
  }

  const from = visible.length === 0 ? 0 : safePage * PAGE_SIZE + 1;
  const to = Math.min(visible.length, (safePage + 1) * PAGE_SIZE);

  return (
    <section className="section" id="tasks" aria-labelledby="tasks-title">
      <div className="wrap">
        <div className="section-head">
          <Kicker icon={LayoutGrid}>Task explorer</Kicker>
          <h2 id="tasks-title">Every measured screen.</h2>
          <p className="lede">Filter the set, open a screenshot, then reveal the answer and the measurement.</p>
        </div>
        <div className="filters" role="group" aria-label="Flaw type">
          <Filter label="All flaws" pressed={flaw === "all"} onClick={() => setFilter("flaw", "all")} />
          {FLAW_ORDER.map((item) => (
            <Filter key={item} flaw={item} label={FLAW_LABEL[item]} pressed={flaw === item} onClick={() => setFilter("flaw", item)} />
          ))}
        </div>
        <div className="filters" role="group" aria-label="Difficulty">
          <Filter label="All difficulties" pressed={difficulty === "all"} onClick={() => setFilter("difficulty", "all")} />
          {DIFFICULTY_ORDER.map((item) => (
            <Filter
              key={item}
              label={item}
              pressed={difficulty === item}
              onClick={() => setFilter("difficulty", item)}
            />
          ))}
        </div>
        <div className="filters" role="group" aria-label="Device">
          <Filter label="All devices" pressed={device === "all"} onClick={() => setFilter("device", "all")} />
          <Filter label="Desktop" pressed={device === "desktop"} onClick={() => setFilter("device", "desktop")} />
          <Filter label="Mobile" pressed={device === "mobile"} onClick={() => setFilter("device", "mobile")} />
        </div>
        <p className="count" aria-live="polite">
          Showing {from}–{to} of {visible.length}
        </p>
        {slice.length === 0 ? (
          <p>No tasks in this filter.</p>
        ) : (
          <ul className="grid">
            {slice.map((task) => (
              <li key={task.id}>
                <button className="task" type="button" onClick={() => setOpenId(task.id)}>
                  <DeviceFrame
                    src={task.image}
                    width={task.width}
                    height={task.height}
                    alt=""
                    device={task.device}
                  />
                  <span>
                    <FlawIcon type={task.flaw_type} />
                    {FLAW_LABEL[task.flaw_type]} · {task.difficulty} · {task.device}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className="pager">
          <button type="button" disabled={safePage === 0} onClick={() => setPage(safePage - 1)}>
            Previous
          </button>
          <span>
            Page {safePage + 1} of {pageCount}
          </span>
          <button type="button" disabled={safePage >= pageCount - 1} onClick={() => setPage(safePage + 1)}>
            Next
          </button>
        </div>
      </div>
      <dialog
        ref={dialogRef}
        className="modal"
        aria-labelledby="task-dialog-title"
        onClose={() => setOpenId(null)}
        onClick={(event) => {
          if (event.target === event.currentTarget) event.currentTarget.close();
        }}
      >
        {openTask ? <TaskDialog task={openTask} onClose={() => dialogRef.current?.close()} /> : null}
      </dialog>
    </section>
  );
}

function TaskDialog({ task, onClose }: { task: Task; onClose: () => void }) {
  const [revealed, setRevealed] = useState(false);
  useEffect(() => setRevealed(false), [task.id]);
  const box = revealed && task.flaw_type !== "none" ? task.box : null;
  return (
    <div className="modal-body">
      <div className="modal-bar">
        <h3 id="task-dialog-title">
          <FlawIcon type={task.flaw_type} />
          {FLAW_LABEL[task.flaw_type]}
        </h3>
        <button type="button" className="button" onClick={onClose}>
          Close
        </button>
      </div>
      <DeviceFrame
        src={task.image}
        width={task.width}
        height={task.height}
        alt={`Screenshot ${task.id}`}
        device={task.device}
        box={box}
      />
      <p className="example-id">
        {task.id} · {task.template} · {task.device} · {task.width}×{task.height}
      </p>
      <p className="question">{task.question}</p>
      {task.options ? (
        <>
          <h4>Options</h4>
          <ul className="options">
            {task.options.map((option) => (
              <li key={option}>{option}</li>
            ))}
          </ul>
        </>
      ) : (
        <p>Answer format: an integer count.</p>
      )}
      {revealed ? (
        <div className="reveal" aria-live="polite">
          <p>
            <strong>Answer.</strong> {String(task.answer)}
          </p>
          <p>
            <strong>Measurement.</strong> {formatMeasured(task)}
          </p>
          {task.flaw_type !== "none" && !task.box ? <p>No bounding box was recorded for this page.</p> : null}
        </div>
      ) : (
        <button type="button" className="button button-solid" onClick={() => setRevealed(true)}>
          Reveal answer + measurement
        </button>
      )}
    </div>
  );
}
