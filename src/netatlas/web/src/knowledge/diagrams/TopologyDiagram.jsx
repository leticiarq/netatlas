import { useId, useState } from "react";
import { topologies } from "../content/topologies.js";

export function TopologyDiagram() {
  const [kind, setKind] = useState("star");
  const labelId = useId();
  const topology = topologies[kind];
  const { nodes, links } = topology;
  return (
    <figure className="diagram topology-diagram" aria-labelledby={labelId}>
      <figcaption id={labelId}>
        <strong>Topologias de rede</strong>
        <span>
          Escolha uma topologia para ver como os dispositivos se interligam.
        </span>
      </figcaption>
      <div className="segmented" role="group" aria-label="Topologia">
        {Object.entries(topologies).map(([key, t]) => (
          <button
            type="button"
            key={key}
            className="small"
            aria-pressed={key === kind}
            onClick={() => setKind(key)}
          >
            {t.name}
          </button>
        ))}
      </div>
      <div className="topology-body">
        <svg
          viewBox="0 0 100 100"
          role="img"
          aria-label={`Topologia em ${topology.name.toLowerCase()} com ${nodes.length} nós`}
        >
          {topology.bus && (
            <line className="topology-bus" x1="4" y1="52" x2="96" y2="52" />
          )}
          {topology.bus &&
            nodes.map((n, i) => (
              <line
                key={`drop-${i}`}
                className="topology-link"
                x1={n.x}
                y1={n.y}
                x2={n.x}
                y2="52"
              />
            ))}
          {links.map(([a, b]) => (
            <line
              key={`${a}-${b}`}
              className="topology-link"
              x1={nodes[a].x}
              y1={nodes[a].y}
              x2={nodes[b].x}
              y2={nodes[b].y}
            />
          ))}
          {nodes.map((n) => (
            <g
              key={n.label}
              className={n.center ? "topology-node center" : "topology-node"}
            >
              <circle cx={n.x} cy={n.y} r={n.center ? 7.5 : 6} />
              <text
                x={n.x}
                y={n.y + (n.center ? 13 : 11.5)}
                textAnchor="middle"
              >
                {n.label}
              </text>
            </g>
          ))}
        </svg>
        <div aria-live="polite">
          <h4>{topology.name}</h4>
          <p>{topology.description}</p>
          <dl className="definition-grid">
            <div>
              <dt>Vantagem</dt>
              <dd>{topology.pros}</dd>
            </div>
            <div>
              <dt>Limitação</dt>
              <dd>{topology.cons}</dd>
            </div>
            <div>
              <dt>Conexões</dt>
              <dd>
                {topology.bus
                  ? `Todos os ${nodes.length} nós no mesmo meio compartilhado.`
                  : links
                      .map(([a, b]) => `${nodes[a].label}–${nodes[b].label}`)
                      .join(", ")}
              </dd>
            </div>
          </dl>
        </div>
      </div>
    </figure>
  );
}
