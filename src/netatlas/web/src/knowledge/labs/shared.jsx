import { useId } from "react";

/** Manual step control: nothing advances on its own. */
export function Stepper({ index, count, onChange, label = "Etapa" }) {
  return (
    <div
      className="diagram-controls"
      role="group"
      aria-label={`Controle de ${label.toLowerCase()}s`}
    >
      <button
        type="button"
        className="small"
        disabled={index <= 0}
        onClick={() => onChange(index - 1)}
      >
        Voltar
      </button>
      <span aria-live="polite">
        {label} {index + 1} de {count}
      </span>
      <button
        type="button"
        className="small"
        disabled={index >= count - 1}
        onClick={() => onChange(index + 1)}
      >
        Avançar
      </button>
      <button
        type="button"
        className="small ghost"
        disabled={index >= count - 1}
        onClick={() => onChange(count - 1)}
      >
        Ir ao fim
      </button>
    </div>
  );
}

/** Numbered list of steps; the current one is marked with text, not only color. */
export function StepList({ steps, index, onSelect, render = (s) => s.text }) {
  return (
    <ol className="step-list">
      {steps.map((step, i) => (
        <li
          key={i}
          className={
            i === index ? "is-current" : i < index ? "is-done" : undefined
          }
        >
          <button
            type="button"
            aria-current={i === index ? "step" : undefined}
            onClick={() => onSelect(i)}
          >
            <span className="step-number">{i + 1}</span>
            <span>
              {render(step)}
              {i === index && <span className="sr-only"> (etapa atual)</span>}
            </span>
          </button>
        </li>
      ))}
    </ol>
  );
}

export function LabField({ label, hint, children, ...props }) {
  const id = useId();
  const hintId = `${id}-hint`;
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children ? (
        <select id={id} aria-describedby={hint ? hintId : undefined} {...props}>
          {children}
        </select>
      ) : (
        <input
          id={id}
          aria-describedby={hint ? hintId : undefined}
          {...props}
        />
      )}
      {hint && (
        <small id={hintId} className="field-hint">
          {hint}
        </small>
      )}
    </div>
  );
}

export function Results({ title = "Resultados", children }) {
  return (
    <section className="lab-results" aria-label={title}>
      <h3>{title}</h3>
      {children}
    </section>
  );
}

export function Explanation({ children }) {
  return (
    <section className="lab-explanation" aria-label="Explicação dos resultados">
      <h3>Explicação</h3>
      {children}
    </section>
  );
}

export function KeyValues({ items }) {
  return (
    <dl className="key-values lab-values">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function ErrorText({ children }) {
  if (!children) return null;
  return (
    <p className="notice notice-error" role="alert">
      {children}
    </p>
  );
}

export const num = (value, digits = 2) =>
  Number(value).toLocaleString("pt-BR", { maximumFractionDigits: digits });
