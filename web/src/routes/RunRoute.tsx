import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { Dataset } from "../components/Dataset";
import { useSite } from "../data";
import { contrastRatio, mixRgb } from "../contrast";

const BLOCKS = [
  { id: "generate", title: "Generate", code: "make generate     # render the 270 pages" },
  {
    id: "validate",
    title: "Validate",
    code: "make validate     # pytest, remeasure every page, write data/tasks.jsonl",
  },
  {
    id: "api",
    title: "API eval",
    code: `$env:GEMINI_API_KEY = "paste-key"
.venv\\Scripts\\python.exe -m eval api --model gemini:gemini-2.5-flash --model openai:gpt-4o
.venv\\Scripts\\python.exe -m eval score
make web`,
  },
  {
    id: "csv",
    title: "Manual CSV",
    code: `.venv\\Scripts\\python.exe -m eval import --model "ChatGPT" --file filled-chatgpt.csv
.venv\\Scripts\\python.exe -m eval score`,
  },
] as const;

const LIMITS = [
  "Pages are synthetic: four templates, one flaw or none, English copy. Real screens with several overlapping flaws are out of scope.",
  "Hard contrast is authored near 4.2:1, so a color-management difference would matter. The pixel check is tuned for deviceScaleFactor 1 and the vendored OFL fonts.",
  "The model comparison covers the 60-task subset, not all 270 pages.",
];

const INK: [number, number, number] = [13, 15, 58];
const PAPER: [number, number, number] = [254, 254, 254];

function CopyButton({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
    } catch {
      const area = document.createElement("textarea");
      area.value = code;
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
    }
    setCopied(true);
  }

  return (
    <button type="button" className={`button copy-morph${copied ? " copied" : ""}`} onClick={() => void copy()}>
      <Copy className="copy-icon" size={16} aria-hidden="true" />
      <Check className="check-icon" size={16} aria-hidden="true" />
      <span>{copied ? "Copied" : "Copy"}</span>
    </button>
  );
}

function ContrastLab() {
  const [amount, setAmount] = useState(72);
  const foreground = mixRgb(INK, PAPER, amount / 100);
  const ratio = contrastRatio(foreground, PAPER);
  const pass = ratio >= 4.5;
  return (
    <article className="glass demo">
      <h2>A demo specimen, not a scored task.</h2>
      <div className="demo-card">
        <p>Studio</p>
        <p className="price" style={{ color: `rgb(${foreground.join(",")})` }} aria-hidden="true">
          $36 / month
        </p>
        <p>$36 / month, painted in the color from the slider. This card is a demo, not a scored task.</p>
      </div>
      <label className="slider" htmlFor="contrast-slider">
        Text color
        <input
          id="contrast-slider"
          type="range"
          min={0}
          max={100}
          value={amount}
          aria-valuetext={`${ratio.toFixed(2)} to 1, ${pass ? "pass" : "fail"}`}
          onChange={(event) => setAmount(Number(event.target.value))}
        />
      </label>
      <p className="ratio-row">
        <span className="ratio">{ratio.toFixed(2)}:1</span>
        <span className="pill" data-pass={pass ? "true" : "false"}>
          {pass ? "Pass" : "Fail"}
        </span>
      </p>
      <p>
        Fail line 4.5:1. rgb({foreground.join(", ")}) on rgb({PAPER.join(", ")}).
      </p>
    </article>
  );
}

export function RunRoute() {
  const data = useSite();
  const [tab, setTab] = useState<(typeof BLOCKS)[number]["id"] | "dataset" | "contrast">("generate");
  const [limitsOpen, setLimitsOpen] = useState(false);
  const block = BLOCKS.find((item) => item.id === tab);

  return (
    <section className="screen run" aria-labelledby="run-title">
      <div className="run-main">
        <header>
          <h1 id="run-title">Run the same measurement, then score replies.</h1>
          <p className="lede">
            Requires Python 3.11 and Node. The Makefile calls .venv\Scripts\python.exe on Windows.
          </p>
        </header>
        <div className="tabs" role="tablist" aria-label="Run commands">
          {BLOCKS.map((item) => (
            <button key={item.id} type="button" role="tab" aria-selected={tab === item.id} onClick={() => setTab(item.id)}>
              {item.title}
            </button>
          ))}
          <button type="button" role="tab" aria-selected={tab === "dataset"} onClick={() => setTab("dataset")}>
            Dataset
          </button>
          <button type="button" role="tab" aria-selected={tab === "contrast"} onClick={() => setTab("contrast")}>
            Contrast
          </button>
        </div>
        <div className="run-panel">
          {block ? (
            <article className="glass code-block">
              <div className="code-head">
                <h2>{block.title}</h2>
                <CopyButton key={block.id} code={block.code} />
              </div>
              <pre className="code">
                <code>{block.code}</code>
              </pre>
            </article>
          ) : null}
          {tab === "dataset" ? (
            <div className="run-scroll">
              <Dataset data={data} />
            </div>
          ) : null}
          {tab === "contrast" ? <ContrastLab /> : null}
        </div>
        <article className="glass verified">
          <h2>How answers are verified</h2>
          <p>
            A page passes only when the measured flaw is the single expected one, it falls in that difficulty&apos;s
            band, and the PNG shows it. Parsing is exact: an integer, yes / no, or one multiple-choice option copied as
            written. make eval scores saved replies once at least two models each have a parsed answer for every task,
            then writes data/results.json.
          </p>
        </article>
        <div className="glass accordion">
          <button type="button" className="accordion-button" aria-expanded={limitsOpen} onClick={() => setLimitsOpen((open) => !open)}>
            Limitations
          </button>
          {limitsOpen ? (
            <ul className="limits">
              {LIMITS.map((limit) => (
                <li key={limit}>{limit}</li>
              ))}
            </ul>
          ) : null}
        </div>
      </div>
      <footer className="run-credit">
        <p>Designed and built by Hariti</p>
        <p>Innodata AI Hackathon</p>
        <p>
          <a href="https://github.com/Hariti076/blindspot">github.com/Hariti076/blindspot</a>
        </p>
      </footer>
    </section>
  );
}
