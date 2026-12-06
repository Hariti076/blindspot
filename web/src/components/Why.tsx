import { EyeOff, Mail, MoveHorizontal, Pointer, ScanEye } from "lucide-react";
import { Kicker } from "../brand";

const HARMS = [
  { icon: EyeOff, text: "A hidden price" },
  { icon: Mail, text: "A clipped email address" },
  { icon: MoveHorizontal, text: "A card shifted out of its row" },
  { icon: Pointer, text: "A control smaller than a thumb" },
];

export function Why() {
  return (
    <section className="section" id="why" aria-labelledby="why-title">
      <div className="wrap why-grid">
        <div>
          <Kicker icon={ScanEye}>Why this exists</Kicker>
          <h2 id="why-title">Models can draw the screen and still miss it.</h2>
          <p className="why-copy">
            Models now generate interfaces. A generated screen can still hide a price, clip an email address, shift a
            card out of its row, or ship a control smaller than a thumb. Judging screenshots by asking another model to
            look at them is circular. Blindspot grades them by measurement instead.
          </p>
        </div>
        <ul className="harms">
          {HARMS.map((harm) => (
            <li className="glass" key={harm.text}>
              <harm.icon className="flaw-icon flaw-icon-low_contrast" size={18} aria-hidden="true" />
              {harm.text}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
