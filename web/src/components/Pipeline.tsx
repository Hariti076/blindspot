import { Workflow } from "lucide-react";
import { Kicker } from "../brand";
import type { Example } from "../types";
import { PipelineAnimation } from "./PipelineAnimation";

export function Pipeline({ example }: { example: Example }) {
  return (
    <section className="section" id="how" aria-labelledby="how-title">
      <div className="wrap">
        <div className="section-head">
          <Kicker icon={Workflow}>How it works</Kicker>
          <h2 id="how-title">Five steps, then a measured answer.</h2>
          <p className="lede">
            A page passes only when the measured flaw is the single expected one, it falls in that difficulty's band,
            and the PNG shows it.
          </p>
        </div>
        <PipelineAnimation example={example} />
      </div>
    </section>
  );
}
