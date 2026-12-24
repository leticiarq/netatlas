import { useId } from "react";
import { encapsulate } from "../lib/encapsulation.js";

/** Stack of protocol data units: one row per layer, header and data blocks. */
export function PduStack({ model, current = -1, reverse = false }) {
  const steps = reverse ? [...model.steps].reverse() : model.steps;
  return (
    <ol className="pdu-stack">
      {steps.map((step) => {
        const index = model.steps.indexOf(step);
        return (
          <li
            key={step.layer}
            className={index === current ? "is-current" : undefined}
            aria-current={index === current ? "step" : undefined}
          >
            <span className="pdu-layer">
              {step.layer}
              <small>
                {step.unit} · {step.size} bytes
              </small>
            </span>
            <span className="pdu-parts">
              {step.parts.map((part) => (
                <span
                  key={part.key}
                  className={`pdu-part ${part.fields || part.key === "fcs" ? "is-header" : ""}`}
                  style={{ flexGrow: Math.max(part.size, 8) }}
                >
                  {part.name}
                </span>
              ))}
            </span>
          </li>
        );
      })}
    </ol>
  );
}

export function EncapsulationDiagram() {
  const labelId = useId();
  const model = encapsulate("GET / HTTP/1.1", "tcp");
  return (
    <figure className="diagram" aria-labelledby={labelId}>
      <figcaption id={labelId}>
        <strong>
          Encapsulamento de uma mensagem curta sobre TCP, IPv4 e Ethernet
        </strong>
        <span>
          Cada camada acrescenta seu cabeçalho (blocos destacados) ao que
          recebeu da camada de cima. Larguras aproximadamente proporcionais ao
          tamanho em bytes, com mínimo visual para blocos pequenos.
        </span>
      </figcaption>
      <PduStack model={model} />
    </figure>
  );
}
