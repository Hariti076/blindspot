import { CircleOff, Ruler, TextCursor } from "lucide-react";
import { Kicker } from "../brand";
import type { SiteData } from "../types";

export function Findings({ data }: { data: SiteData }) {
  const gemini = data.summary["gemini-2.5-flash"];
  const gemma = data.summary["gemma3:4b"];
  const cards = [
    {
      icon: TextCursor,
      tone: "flaw-icon-text_overflow",
      title: "Clipped text is the easiest",
      body: `Clipped text is the easiest flaw for both models. gemini-2.5-flash scored ${gemini.by_flaw.text_overflow.correct}/${gemini.by_flaw.text_overflow.total}. gemma3:4b scored ${gemma.by_flaw.text_overflow.correct}/${gemma.by_flaw.text_overflow.total}.`,
    },
    {
      icon: CircleOff,
      tone: "flaw-icon-none",
      title: "Clean screens are the hardest",
      body: `Clean screens are the hardest. Both models report a flaw where the measurement found none. gemini-2.5-flash scored ${gemini.by_flaw.none.correct}/${gemini.by_flaw.none.total}. gemma3:4b scored ${gemma.by_flaw.none.correct}/${gemma.by_flaw.none.total}.`,
    },
    {
      icon: Ruler,
      tone: "flaw-icon-misalignment",
      title: "Difficulty barely moves Gemini",
      body: `gemini-2.5-flash scored ${gemini.by_difficulty.easy.correct}/${gemini.by_difficulty.easy.total} easy, ${gemini.by_difficulty.medium.correct}/${gemini.by_difficulty.medium.total} medium, and ${gemini.by_difficulty.hard.correct}/${gemini.by_difficulty.hard.total} hard. Difficulty barely moves the score, so the failure is detection, not fine measurement.`,
    },
  ];
  return (
    <section className="section" id="findings" aria-labelledby="findings-title">
      <div className="wrap">
        <div className="section-head">
          <Kicker icon={Ruler}>Key findings</Kicker>
          <h2 id="findings-title">Three things the 60-task run shows.</h2>
          <p className="lede">These figures cover the scored tasks, not the other validated pages.</p>
        </div>
        <div className="findings">
          {cards.map((card) => (
            <article className="glass finding" key={card.title}>
              <card.icon className={card.tone} size={22} aria-hidden="true" />
              <h3>{card.title}</h3>
              <p>{card.body}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
