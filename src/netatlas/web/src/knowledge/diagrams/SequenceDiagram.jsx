import { useId, useState } from "react";
import { sequences } from "../content/sequences.js";

/**
 * Numbered message sequence. Nothing moves on its own: the reader selects a
 * message or steps with Anterior/Próxima, so there is no animation to pause.
 */
export function SequenceDiagram({ id }) {
  const sequence = sequences[id];
  const [current, setCurrent] = useState(0);
  const labelId = useId();
  const lanes = sequence.participants.map(([key]) => key);
  const count = lanes.length;
  const step = sequence.steps[current];
  const name = (key) => sequence.participants.find(([k]) => k === key)[1];
  return (
    <figure className="diagram sequence-diagram" aria-labelledby={labelId}>
      <figcaption id={labelId}>
        <strong>{sequence.title}</strong>
        <span>
          Diagrama de sequência com {sequence.steps.length} etapas numeradas.
          Fonte: {sequence.source}.
        </span>
      </figcaption>
      <div className="sequence-scroll">
        <div
          className="sequence"
          style={{ "--lanes": count, minWidth: `${count * 130}px` }}
        >
          <div className="sequence-heads" aria-hidden="true">
            {sequence.participants.map(([key, label]) => (
              <span key={key}>{label}</span>
            ))}
          </div>
          <ol className="sequence-steps">
            {sequence.steps.map((s, i) => {
              const from = lanes.indexOf(s.from);
              const to = lanes.indexOf(s.to);
              const self = from === to;
              const left = Math.min(from, to);
              const span = Math.abs(to - from);
              const description = self
                ? `${name(s.from)}: ${s.label}`
                : `${name(s.from)} para ${name(s.to)}: ${s.label}${
                    s.broadcast ? " (broadcast)" : ""
                  }`;
              return (
                <li key={i}>
                  <button
                    type="button"
                    className={`sequence-step ${i === current ? "is-selected" : ""}`}
                    aria-pressed={i === current}
                    aria-label={`Etapa ${i + 1}. ${description}`}
                    onClick={() => setCurrent(i)}
                  >
                    <span className="lane-lines" aria-hidden="true">
                      {lanes.map((key) => (
                        <span key={key} />
                      ))}
                    </span>
                    {self ? (
                      <span
                        className="sequence-note"
                        style={{
                          left: `calc(${(from + 0.5) * (100 / count)}% - 60px)`,
                        }}
                        aria-hidden="true"
                      >
                        <b>{i + 1}</b> {s.label}
                      </span>
                    ) : (
                      <span
                        className={`sequence-arrow ${to > from ? "to-right" : "to-left"} ${
                          s.broadcast ? "broadcast" : ""
                        }`}
                        style={{
                          left: `${(left + 0.5) * (100 / count)}%`,
                          width: `${span * (100 / count)}%`,
                        }}
                        aria-hidden="true"
                      >
                        <span className="sequence-label">
                          <b>{i + 1}</b> {s.label}
                        </span>
                      </span>
                    )}
                  </button>
                </li>
              );
            })}
          </ol>
        </div>
      </div>
      <div className="diagram-controls">
        <button
          type="button"
          className="small"
          disabled={current === 0}
          onClick={() => setCurrent((c) => c - 1)}
        >
          Anterior
        </button>
        <span>
          Etapa {current + 1} de {sequence.steps.length}
        </span>
        <button
          type="button"
          className="small"
          disabled={current === sequence.steps.length - 1}
          onClick={() => setCurrent((c) => c + 1)}
        >
          Próxima
        </button>
      </div>
      <div className="diagram-detail" aria-live="polite">
        <h4>
          {current + 1}. {step.label}
        </h4>
        <p className="diagram-route">
          {step.from === step.to
            ? `Ação local em ${name(step.from)}`
            : `${name(step.from)} → ${name(step.to)}${step.broadcast ? " · broadcast" : ""}`}
        </p>
        <p>{step.detail}</p>
      </div>
    </figure>
  );
}
