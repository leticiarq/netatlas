import { useId } from "react";
import { interpret } from "./interpret.js";

const groups = [
  ["facts", "Fatos observados"],
  ["causes", "Possíveis causas"],
  ["inconclusive", "Inconclusivo"],
  ["limits", "Limitações do diagnóstico"],
];

/** Rule-based explanation shown under every diagnostic result, or of a
 *  `reading` already computed (a value written in an Atlas question). */
export function Interpretation({ data, reading = interpret(data) }) {
  const id = useId();
  if (!reading) return null;
  return (
    <section className="interpretation" aria-labelledby={id}>
      <h3 id={id}>Como interpretar este resultado</h3>
      <div className="interpretation-groups">
        {groups
          .filter(([key]) => reading[key].length)
          .map(([key, title]) => (
            <div key={key} className={`interpretation-${key}`}>
              <h4>{title}</h4>
              <ul>
                {reading[key].map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </div>
          ))}
      </div>
      {reading.learn.length > 0 && (
        <p className="footnote">
          Aprenda mais:{" "}
          {reading.learn.map(([label, href], i) => (
            <span key={href}>
              {i > 0 && " · "}
              <a href={href}>{label}</a>
            </span>
          ))}
        </p>
      )}
    </section>
  );
}
