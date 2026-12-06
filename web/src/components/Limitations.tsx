import { Shield } from "lucide-react";
import { Kicker } from "../brand";

const LIMITS = [
  "Pages are synthetic: four templates, one flaw or none, English copy. Real screens with several overlapping flaws are out of scope.",
  "Hard contrast is authored near 4.2:1, so a color-management difference would matter. The pixel check is tuned for deviceScaleFactor 1 and the vendored OFL fonts.",
  "The model comparison covers the 60-task subset, not all 270 pages.",
];

export function Limitations() {
  return (
    <section className="section" id="limits" aria-labelledby="limits-title">
      <div className="wrap">
        <div className="section-head">
          <Kicker icon={Shield}>Limitations</Kicker>
          <h2 id="limits-title">What this run does not claim.</h2>
        </div>
        <ul className="limits">
          {LIMITS.map((limit) => (
            <li className="glass" key={limit}>
            <Shield className="flaw-icon flaw-icon-low_contrast" size={18} aria-hidden="true" />
            <span>{limit}</span>
          </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
