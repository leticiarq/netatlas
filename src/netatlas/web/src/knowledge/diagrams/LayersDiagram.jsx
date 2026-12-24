import { useId, useState } from "react";
import { fiveLayers, osiLayers, tcpipLayers } from "../content/layers.js";

/* Grid rows: OSI layer 7 is row 1, layer 1 is row 7. */
const rowsOf = (covers) => ({
  gridRow: `${8 - Math.max(...covers)} / span ${covers.length}`,
});

export function LayerDetail({ layer }) {
  const tcpip = tcpipLayers.find((l) => l.id === layer.tcpip);
  const five = fiveLayers.find((l) => l.id === layer.five);
  return (
    <div className="layer-detail">
      <h4>
        Camada {layer.n} · {layer.name}
      </h4>
      <dl className="definition-grid">
        <div>
          <dt>Responsabilidade</dt>
          <dd>{layer.role}</dd>
        </div>
        <div>
          <dt>Unidade de dados</dt>
          <dd>{layer.pdu}</dd>
        </div>
        <div>
          <dt>Protocolos e padrões</dt>
          <dd>{layer.protocols.join(" · ")}</dd>
        </div>
        <div>
          <dt>Equipamentos relacionados</dt>
          <dd>{layer.equipment.join(" · ")}</dd>
        </div>
        <div>
          <dt>No TCP/IP e no modelo de cinco camadas</dt>
          <dd>
            {tcpip.name} · {five.name}
          </dd>
        </div>
        <div>
          <dt>Relação com as demais camadas</dt>
          <dd>{layer.relation}</dd>
        </div>
      </dl>
    </div>
  );
}

/**
 * OSI, TCP/IP and five-layer models side by side. Selecting an OSI layer
 * highlights the layers that cover it in the other models.
 */
export function LayersDiagram({ value, onChange, detail = true }) {
  const [own, setOwn] = useState(4);
  const selected = value ?? own;
  const select = onChange ?? setOwn;
  const labelId = useId();
  const layer = osiLayers.find((l) => l.n === selected);
  return (
    <figure className="diagram layers-diagram" aria-labelledby={labelId}>
      <figcaption id={labelId}>
        <strong>Modelos OSI, TCP/IP e de cinco camadas lado a lado</strong>
        <span>
          Selecione uma camada OSI; as camadas correspondentes dos outros
          modelos ficam destacadas e marcadas com “corresponde”.
        </span>
      </figcaption>
      <div className="layers-grid">
        <div className="layers-head">OSI</div>
        <div className="layers-head">TCP/IP</div>
        <div className="layers-head">Cinco camadas (Kurose e Ross)</div>
        <div
          className="layers-column"
          role="group"
          aria-label="Camadas do modelo OSI"
        >
          {osiLayers.map((l) => (
            <button
              type="button"
              key={l.n}
              className={`layer-block ${l.n === selected ? "is-selected" : ""}`}
              aria-pressed={l.n === selected}
              onClick={() => select(l.n)}
            >
              <span className="layer-number">{l.n}</span> {l.name}
            </button>
          ))}
        </div>
        {[
          ["TCP/IP", tcpipLayers],
          ["Cinco camadas", fiveLayers],
        ].map(([name, model]) => (
          <ul
            className="layers-column"
            key={name}
            aria-label={`Camadas do modelo ${name}`}
          >
            {model.map((l) => {
              const match = l.covers.includes(selected);
              return (
                <li
                  key={l.id}
                  className={`layer-block passive ${match ? "is-match" : ""}`}
                  style={rowsOf(l.covers)}
                >
                  {l.name}
                  {match && <small> corresponde</small>}
                </li>
              );
            })}
          </ul>
        ))}
      </div>
      {detail && (
        <div className="diagram-detail" aria-live="polite">
          <LayerDetail layer={layer} />
        </div>
      )}
    </figure>
  );
}
