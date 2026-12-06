import { ChartColumn } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { FlawIcon, Kicker, ModelBadge } from "../brand";
import { DIFFICULTY_ORDER, FLAW_LABEL, FLAW_ORDER, type ScoreBucket, type SiteData } from "../types";

const FILLS = ["#4c8dff", "#ff4d9a"];
const CHART = {
  dark: { text: "#f4f7fb", line: "#8b97b3", surface: "#141a2e" },
  light: { text: "#0b1020", line: "#6b7388", surface: "#ffffff" },
};

export function Results({ data, theme }: { data: SiteData; theme: "light" | "dark" }) {
  const palette = CHART[theme];
  const text = palette.text;
  const line = palette.line;
  const surface = palette.surface;

  return (
    <section className="section" id="results" aria-labelledby="results-title">
      <div className="wrap">
        <div className="section-head">
          <Kicker icon={ChartColumn}>Results</Kicker>
          <h2 id="results-title">What the two complete runs scored.</h2>
          <p className="lede">
            {data.scored_tasks}-task subset, seed 270 (12 per flaw, 20 per difficulty). Temperature 0, exact-match
            parsing. Any reply that is not the answer alone scores incorrect. Both models answered every task.
          </p>
        </div>
        <div className="leaderboard">
          {data.models.map((model) => {
            const summary = data.summary[model];
            return (
              <article className="glass score-card" key={model}>
                <h3>
                  <ModelBadge model={model} />
                </h3>
                <p className="score-main">
                  {summary.correct}/{summary.total}
                </p>
                <p>{summary.accuracy.toFixed(4)}</p>
              </article>
            );
          })}
        </div>
        <ScoreChart
          title="By flaw type"
          caption="Correct answers. Each flaw has the same number of scored tasks."
          rows={chartRows(data, "by_flaw", FLAW_ORDER, FLAW_LABEL)}
          models={data.models}
          text={text}
          line={line}
          surface={surface}
        />
        <ScoreChart
          title="By difficulty"
          caption="Correct answers. Each difficulty has the same number of scored tasks."
          rows={chartRows(
            data,
            "by_difficulty",
            DIFFICULTY_ORDER,
            { easy: "Easy", medium: "Medium", hard: "Hard" },
          )}
          models={data.models}
          text={text}
          line={line}
          surface={surface}
        />
      </div>
    </section>
  );
}

function chartRows(
  data: SiteData,
  kind: "by_flaw" | "by_difficulty",
  keys: readonly string[],
  labels: Record<string, string>,
) {
  return keys.map((key) => ({
    name: labels[key] ?? key,
    cells: data.models.map((model) => ({
      model,
      bucket: data.summary[model][kind][key],
    })),
  }));
}

function ScoreChart({
  title,
  caption,
  rows,
  models,
  text,
  line,
  surface,
}: {
  title: string;
  caption: string;
  rows: { name: string; cells: { model: string; bucket: ScoreBucket }[] }[];
  models: string[];
  text: string;
  line: string;
  surface: string;
}) {
  const chartData = rows.map((row) => {
    const entry: Record<string, string | number> = { name: row.name };
    for (const cell of row.cells) entry[cell.model] = cell.bucket.correct;
    return entry;
  });
  const tallest = Math.max(...rows.flatMap((row) => row.cells.map((cell) => cell.bucket.total)), 1);
  return (
    <div className="chart-block">
      <h3>{title}</h3>
      <p>{caption}</p>
      <div className="chart-frame" style={{ height: rows.length * 64 + 72 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} layout="vertical" margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
            <CartesianGrid horizontal={false} stroke={line} />
            <XAxis type="number" domain={[0, tallest]} allowDecimals={false} tick={{ fill: text, fontSize: 12 }} />
            <YAxis type="category" dataKey="name" width={118} tick={{ fill: text, fontSize: 13 }} />
            <Tooltip
              contentStyle={{ background: surface, color: text, border: `1px solid ${line}` }}
              labelStyle={{ color: text }}
              itemStyle={{ color: text }}
            />
            <Legend
              formatter={(value) => (
                <span style={{ color: text }}>{value}</span>
              )}
            />
            {models.map((model, index) => (
              <Bar key={model} dataKey={model} fill={FILLS[index % FILLS.length]} isAnimationActive={false} />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="table-wrap">
        <table>
          <caption>
            {title}. Correct answers out of the scored tasks in that group.
          </caption>
          <thead>
            <tr>
              <th scope="col">{title.replace("By ", "")}</th>
              {models.map((model) => (
                <th scope="col" key={model}>
                  {model}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.name}>
                <th scope="row">
                  <span className="flaw-name">
                    <FlawIcon type={FLAW_ORDER.find((item) => FLAW_LABEL[item] === row.name) ?? ""} />
                    {row.name}
                  </span>
                </th>
                {row.cells.map((cell) => (
                  <td key={cell.model}>
                    {cell.bucket.correct}/{cell.bucket.total}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
