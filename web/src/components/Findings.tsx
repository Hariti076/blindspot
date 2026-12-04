import type { SiteData } from "../types";

export function Findings({ data }: { data: SiteData }) {
  return (
    <section className="section wrap" id="findings" aria-labelledby="findings-title">
      <div className="section-head">
        <p className="kicker">Findings</p>
        <h2 id="findings-title">What the pages actually contain.</h2>
        <p className="lede">
          {data.placeholder
            ? "These three notes are measured from the screenshots. Model strengths and misses replace them after a real eval."
            : "Written from the scored runs."}
        </p>
      </div>
      <div className="findings">
        {data.findings.map((finding) => (
          <article className="finding" key={finding.id}>
            <img src={finding.image} alt="" loading="lazy" decoding="async" />
            <h3>{finding.title}</h3>
            <p>{finding.body}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
