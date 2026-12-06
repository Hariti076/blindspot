import { useState } from "react";
import { Terminal } from "lucide-react";
import { Kicker } from "../brand";

const BLOCKS = [
  {
    title: "Generate",
    code: "make generate     # render the 270 pages",
  },
  {
    title: "Validate",
    code: "make validate     # pytest, remeasure every page, write data/tasks.jsonl",
  },
  {
    title: "API eval",
    code: `$env:GEMINI_API_KEY = "paste-key"
.venv\\Scripts\\python.exe -m eval api --model gemini:gemini-2.5-flash --model openai:gpt-4o
.venv\\Scripts\\python.exe -m eval score
make web`,
  },
  {
    title: "Manual CSV import",
    code: `.venv\\Scripts\\python.exe -m eval import --model "ChatGPT" --file filled-chatgpt.csv
.venv\\Scripts\\python.exe -m eval score`,
  },
];

export function ScoreModel() {
  return (
    <section className="section" id="score" aria-labelledby="score-title">
      <div className="wrap">
        <div className="section-head">
          <Kicker icon={Terminal}>Score your own model</Kicker>
          <h2 id="score-title">Run the same measurement, then score replies.</h2>
          <p className="lede">
            Requires Python 3.11 and Node. The Makefile calls .venv\Scripts\python.exe on Windows. make eval scores
            saved replies once at least two models each have a parsed answer for every task, then writes
            data/results.json. API mode reads OPENAI_API_KEY, ANTHROPIC_API_KEY, or GEMINI_API_KEY / GOOGLE_API_KEY.
            Manual mode exports screenshots and data/manual/template.csv. Paste each image into a chat model with the
            question, then import one filled file per model. Parsing is exact: an integer, yes / no, or one
            multiple-choice option copied as written.
          </p>
        </div>
        <div className="code-stack">
          {BLOCKS.map((block) => (
            <CopyBlock key={block.title} title={block.title} code={block.code} />
          ))}
        </div>
      </div>
    </section>
  );
}

function CopyBlock({ title, code }: { title: string; code: string }) {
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
    <div className="glass code-block">
      <div className="code-head">
        <h3>{title}</h3>
        <button type="button" className="button" onClick={() => void copy()}>
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="code">
        <code>{code}</code>
      </pre>
    </div>
  );
}
