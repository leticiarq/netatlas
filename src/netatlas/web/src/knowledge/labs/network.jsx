import { useState } from "react";
import {
  dijkstra,
  evaluate,
  pathTo,
  routingLinks,
  routingNodes,
  ttlWalk,
  validateRule,
  vlanDevices,
  vlanPath,
  vlanSubnets,
} from "../lib/network-sims.js";
import {
  ErrorText,
  Explanation,
  LabField,
  Results,
  Stepper,
} from "./shared.jsx";

/* ---------- LAB-09 ---------- */

export function TtlLab() {
  const [ttl, setTtl] = useState("3");
  const [routers, setRouters] = useState("5");
  const [step, setStep] = useState(0);
  let walk = null;
  let error = "";
  try {
    if (!(Number(routers) >= 1 && Number(routers) <= 10))
      throw new Error("Use de 1 a 10 roteadores.");
    walk = ttlWalk(Number(ttl), Number(routers));
  } catch (e) {
    error = e.message;
  }
  const count = walk ? walk.hops.length + 1 : 0;
  const shown = walk ? walk.hops.slice(0, step) : [];
  const finished = walk && step === count - 1;
  return (
    <>
      <div className="form-grid">
        <LabField
          label="TTL inicial"
          type="number"
          min="1"
          max="255"
          value={ttl}
          onChange={(e) => {
            setTtl(e.target.value);
            setStep(0);
          }}
          hint="Sistemas costumam usar 64, 128 ou 255."
        />
        <LabField
          label="Roteadores até o destino"
          type="number"
          min="1"
          max="10"
          value={routers}
          onChange={(e) => {
            setRouters(e.target.value);
            setStep(0);
          }}
        />
      </div>
      <ErrorText>{error}</ErrorText>
      {walk && (
        <>
          <Stepper
            index={step}
            count={count}
            onChange={setStep}
            label="Salto"
          />
          <ol className="hop-row" aria-label="Caminho do pacote">
            <li className="hop-endpoint">
              Origem
              <span className="mono">TTL {ttl}</span>
            </li>
            {Array.from({ length: Number(routers) }, (_, i) => {
              const hop = shown[i];
              return (
                <li
                  key={i}
                  className={
                    hop?.expired ? "is-expired" : hop ? "is-passed" : undefined
                  }
                >
                  R{i + 1}
                  <span className="mono">
                    {hop ? `TTL ${hop.before} → ${hop.after}` : "—"}
                  </span>
                  {hop?.expired && <em>descartado</em>}
                </li>
              );
            })}
            <li
              className={`hop-endpoint ${finished && walk.delivered ? "is-passed" : ""}`}
            >
              Destino
              {finished && walk.delivered && <em>recebido</em>}
            </li>
          </ol>
          <Results>
            <p aria-live="polite">
              {finished
                ? walk.message
                : step === 0
                  ? "O pacote sai da origem. Avance para ver cada roteador decrementar o TTL."
                  : `R${step} recebeu o pacote com TTL ${walk.hops[step - 1].before} e o encaminhou com TTL ${walk.hops[step - 1].after}.`}
            </p>
          </Results>
          <Explanation>
            <p>
              Cada roteador subtrai 1 do TTL (Hop Limit no IPv6) antes de
              encaminhar. O roteador que zera o contador descarta o pacote e
              envia à origem um ICMP Time Exceeded, com o próprio endereço como
              origem. Isso impede que pacotes circulem para sempre em laços de
              roteamento.
            </p>
            <p>
              O traceroute explora esse comportamento: envia sondas com TTL 1,
              2, 3… e cada Time Exceeded revela um roteador do caminho. Com TTL{" "}
              {ttl} e {routers} roteador(es),{" "}
              {walk.delivered
                ? "o pacote chega ao destino."
                : `a sonda revela R${walk.hops.length}.`}
            </p>
          </Explanation>
        </>
      )}
    </>
  );
}

/* ---------- LAB-10 ---------- */

const position = {
  A: [10, 50],
  B: [32, 18],
  C: [32, 82],
  D: [66, 18],
  E: [66, 82],
  F: [90, 50],
};

export function RoutingLab() {
  const [links, setLinks] = useState(routingLinks);
  const [source, setSource] = useState("A");
  const [target, setTarget] = useState("F");
  const { dist, prev, order } = dijkstra(routingNodes, links, source);
  const path = dist[target] < Infinity ? pathTo(prev, target) : [];
  const onPath = (l) => {
    const i = path.indexOf(l.a);
    const j = path.indexOf(l.b);
    return i >= 0 && j >= 0 && Math.abs(i - j) === 1;
  };
  const update = (id, change) =>
    setLinks((all) => all.map((l) => (l.id === id ? { ...l, ...change } : l)));
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Origem"
          value={source}
          onChange={(e) => setSource(e.target.value)}
        >
          {routingNodes.map((n) => (
            <option key={n}>{n}</option>
          ))}
        </LabField>
        <LabField
          label="Destino"
          value={target}
          onChange={(e) => setTarget(e.target.value)}
        >
          {routingNodes.map((n) => (
            <option key={n}>{n}</option>
          ))}
        </LabField>
      </div>
      <div className="routing-layout">
        <svg
          viewBox="0 0 100 100"
          className="routing-graph"
          role="img"
          aria-label={`Topologia com seis roteadores. Menor caminho de ${source} a ${target}: ${path.join(" → ") || "inexistente"}.`}
        >
          {links.map((l) => {
            const [x1, y1] = position[l.a];
            const [x2, y2] = position[l.b];
            return (
              <g
                key={l.id}
                className={`route-link ${l.down ? "down" : ""} ${onPath(l) ? "on-path" : ""}`}
              >
                <line x1={x1} y1={y1} x2={x2} y2={y2} />
                <text
                  x={(x1 + x2) / 2}
                  y={(y1 + y2) / 2 - 2}
                  textAnchor="middle"
                >
                  {l.down ? "×" : l.cost}
                </text>
              </g>
            );
          })}
          {routingNodes.map((n) => (
            <g
              key={n}
              className={`route-node ${path.includes(n) ? "on-path" : ""}`}
            >
              <circle cx={position[n][0]} cy={position[n][1]} r="6" />
              <text
                x={position[n][0]}
                y={position[n][1] + 2}
                textAnchor="middle"
              >
                {n}
              </text>
            </g>
          ))}
        </svg>
        <div className="table-scroll">
          <table className="compact">
            <caption>Enlaces: custo e disponibilidade</caption>
            <thead>
              <tr>
                <th scope="col">Enlace</th>
                <th scope="col">Custo</th>
                <th scope="col">Ativo</th>
              </tr>
            </thead>
            <tbody>
              {links.map((l) => (
                <tr key={l.id}>
                  <td>
                    {l.id}
                    {onPath(l) && <small> (no caminho)</small>}
                  </td>
                  <td>
                    <input
                      type="number"
                      min="1"
                      max="99"
                      className="inline-number"
                      aria-label={`Custo do enlace ${l.id}`}
                      value={l.cost}
                      onChange={(e) => {
                        const v = Math.min(
                          99,
                          Math.max(1, Number(e.target.value) || 1),
                        );
                        update(l.id, { cost: v });
                      }}
                    />
                  </td>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`Enlace ${l.id} ativo`}
                      checked={!l.down}
                      onChange={(e) =>
                        update(l.id, { down: !e.target.checked })
                      }
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <Results>
        <p aria-live="polite">
          {path.length
            ? `Menor caminho de ${source} a ${target}: ${path.join(" → ")}, custo total ${dist[target]}.`
            : `Não há caminho de ${source} a ${target} com os enlaces ativos.`}
        </p>
        <div className="table-scroll">
          <table className="compact">
            <caption>
              Execução do algoritmo de Dijkstra a partir de {source}
            </caption>
            <thead>
              <tr>
                <th scope="col">Passo</th>
                <th scope="col">Nó fixado</th>
                <th scope="col">Distância</th>
                <th scope="col">Atualizações</th>
              </tr>
            </thead>
            <tbody>
              {order.map((o, i) => (
                <tr key={o.node}>
                  <td>{i + 1}</td>
                  <td>{o.node}</td>
                  <td>{o.distance}</td>
                  <td>{o.updates.join("; ") || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Results>
      <Explanation>
        <p>
          Em cada passo, Dijkstra fixa o nó não visitado de menor distância e
          tenta melhorar a distância dos vizinhos por ele. Com custos não
          negativos, a distância fixada já é a menor possível.
        </p>
        <p>
          Protocolos de estado de enlace, como o OSPF, distribuem a topologia a
          todos os roteadores e cada um roda um cálculo desse tipo. Este
          laboratório mostra só o algoritmo; não implementa o OSPF (áreas, LSAs,
          adjacências, temporizadores).
        </p>
      </Explanation>
    </>
  );
}

/* ---------- LAB-15 ---------- */

export function VlanLab() {
  const [assign, setAssign] = useState({ a: 10, b: 10, c: 20, d: 20, e: 30 });
  const [from, setFrom] = useState("a");
  const [to, setTo] = useState("c");
  const [routing, setRouting] = useState(false);
  const result = vlanPath(assign, from, to, routing);
  return (
    <>
      <div className="table-scroll">
        <table className="compact">
          <caption>Dispositivos e VLAN da porta de acesso</caption>
          <thead>
            <tr>
              <th scope="col">Dispositivo</th>
              <th scope="col">VLAN</th>
              <th scope="col">Sub-rede da VLAN</th>
            </tr>
          </thead>
          <tbody>
            {vlanDevices.map((d) => (
              <tr key={d.id}>
                <td>{d.name}</td>
                <td>
                  <select
                    aria-label={`VLAN de ${d.name}`}
                    value={assign[d.id]}
                    onChange={(e) =>
                      setAssign({ ...assign, [d.id]: Number(e.target.value) })
                    }
                  >
                    {[10, 20, 30].map((v) => (
                      <option key={v} value={v}>
                        VLAN {v}
                      </option>
                    ))}
                  </select>
                </td>
                <td className="mono">{vlanSubnets[assign[d.id]]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="form-grid">
        <LabField
          label="Origem"
          value={from}
          onChange={(e) => setFrom(e.target.value)}
        >
          {vlanDevices.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </LabField>
        <LabField
          label="Destino"
          value={to}
          onChange={(e) => setTo(e.target.value)}
        >
          {vlanDevices.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </LabField>
        <div className="field check">
          <input
            id="vlan-routing"
            type="checkbox"
            checked={routing}
            onChange={(e) => setRouting(e.target.checked)}
          />
          <label htmlFor="vlan-routing">
            Roteamento entre VLANs habilitado
          </label>
        </div>
      </div>
      <Results>
        <p className="lab-status" aria-live="polite">
          {result.ok ? "Comunicação possível." : "Comunicação bloqueada."}
        </p>
        <ol>
          {result.steps.map((s) => (
            <li key={s}>{s}</li>
          ))}
        </ol>
      </Results>
      <Explanation>
        <p>
          Cada VLAN é um domínio de broadcast separado, normalmente com sua
          própria sub-rede IP. Ao trocar a VLAN de um dispositivo, mantenha em
          mente que, na prática, o endereço IP também mudaria para a sub-rede da
          nova VLAN.
        </p>
        <p>
          Portas access pertencem a uma VLAN e enviam quadros sem tag; enlaces
          trunk transportam várias VLANs e marcam cada quadro com a tag IEEE
          802.1Q. A comunicação entre VLANs exige um roteador ou switch de
          camada 3, onde também podem ser aplicadas regras de filtragem.
        </p>
      </Explanation>
    </>
  );
}

/* ---------- LAB-16 ---------- */

const initialRules = [
  {
    action: "allow",
    protocol: "tcp",
    src: "any",
    dst: "192.0.2.10",
    port: "443",
  },
  {
    action: "deny",
    protocol: "tcp",
    src: "198.51.100.0/24",
    dst: "any",
    port: "any",
  },
  {
    action: "allow",
    protocol: "icmp",
    src: "192.0.2.0/24",
    dst: "any",
    port: "any",
  },
  {
    action: "allow",
    protocol: "udp",
    src: "any",
    dst: "192.0.2.53",
    port: "53",
  },
];

export function FirewallLab() {
  const [rules, setRules] = useState(initialRules);
  const [policy, setPolicy] = useState("deny");
  const [packet, setPacket] = useState({
    protocol: "tcp",
    src: "198.51.100.7",
    dst: "192.0.2.10",
    port: "443",
  });
  const [result, setResult] = useState(null);
  const errors = rules.flatMap((r, i) =>
    validateRule(r).map((m) => `Regra ${i + 1}: ${m}`),
  );
  const packetError =
    !/^\d{1,3}(\.\d{1,3}){3}$/.test(packet.src) ||
    !/^\d{1,3}(\.\d{1,3}){3}$/.test(packet.dst)
      ? "Origem e destino do pacote devem ser IPv4."
      : packet.protocol !== "icmp" &&
          !(Number(packet.port) >= 1 && Number(packet.port) <= 65535)
        ? "Porta do pacote entre 1 e 65535."
        : "";
  const edit = (i, change) => {
    setRules((all) => all.map((r, j) => (j === i ? { ...r, ...change } : r)));
    setResult(null);
  };
  const move = (i, delta) => {
    setRules((all) => {
      const next = [...all];
      [next[i], next[i + delta]] = [next[i + delta], next[i]];
      return next;
    });
    setResult(null);
  };
  return (
    <>
      <p className="simulation-notice">
        <strong>Regras fictícias.</strong> Nada aqui altera o firewall do
        sistema operacional ou do servidor NetAtlas.
      </p>
      <div className="table-scroll">
        <table className="compact rule-table">
          <caption>Regras avaliadas de cima para baixo</caption>
          <thead>
            <tr>
              <th scope="col">#</th>
              <th scope="col">Ação</th>
              <th scope="col">Protocolo</th>
              <th scope="col">Origem</th>
              <th scope="col">Destino</th>
              <th scope="col">Porta</th>
              <th scope="col">Ordem</th>
            </tr>
          </thead>
          <tbody>
            {rules.map((r, i) => (
              <tr
                key={i}
                className={result?.rule === i ? "is-current" : undefined}
              >
                <td>{i + 1}</td>
                <td>
                  <select
                    aria-label={`Ação da regra ${i + 1}`}
                    value={r.action}
                    onChange={(e) => edit(i, { action: e.target.value })}
                  >
                    <option value="allow">Permitir</option>
                    <option value="deny">Bloquear</option>
                  </select>
                </td>
                <td>
                  <select
                    aria-label={`Protocolo da regra ${i + 1}`}
                    value={r.protocol}
                    onChange={(e) =>
                      edit(i, {
                        protocol: e.target.value,
                        ...(e.target.value === "icmp" ? { port: "any" } : {}),
                      })
                    }
                  >
                    {["any", "tcp", "udp", "icmp"].map((p) => (
                      <option key={p} value={p}>
                        {p === "any" ? "qualquer" : p.toUpperCase()}
                      </option>
                    ))}
                  </select>
                </td>
                {["src", "dst", "port"].map((key) => (
                  <td key={key}>
                    <input
                      className="inline-text"
                      aria-label={`${key === "src" ? "Origem" : key === "dst" ? "Destino" : "Porta"} da regra ${i + 1}`}
                      value={r[key]}
                      maxLength="18"
                      disabled={key === "port" && r.protocol === "icmp"}
                      onChange={(e) =>
                        edit(i, { [key]: e.target.value.trim() })
                      }
                    />
                  </td>
                ))}
                <td className="rule-actions">
                  <button
                    type="button"
                    className="small ghost"
                    disabled={i === 0}
                    onClick={() => move(i, -1)}
                  >
                    Subir<span className="sr-only"> regra {i + 1}</span>
                  </button>
                  <button
                    type="button"
                    className="small ghost"
                    disabled={i === rules.length - 1}
                    onClick={() => move(i, 1)}
                  >
                    Descer<span className="sr-only"> regra {i + 1}</span>
                  </button>
                  <button
                    type="button"
                    className="small ghost"
                    onClick={() => {
                      setRules((all) => all.filter((_, j) => j !== i));
                      setResult(null);
                    }}
                  >
                    Remover<span className="sr-only"> regra {i + 1}</span>
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="toolbar">
        <button
          type="button"
          className="small"
          disabled={rules.length >= 8}
          onClick={() =>
            setRules((all) => [
              ...all,
              {
                action: "allow",
                protocol: "tcp",
                src: "any",
                dst: "any",
                port: "80",
              },
            ])
          }
        >
          Adicionar regra
        </button>
        <LabField
          label="Política padrão"
          value={policy}
          onChange={(e) => {
            setPolicy(e.target.value);
            setResult(null);
          }}
        >
          <option value="deny">Bloquear (negar por padrão)</option>
          <option value="allow">Permitir</option>
        </LabField>
      </div>
      <ErrorText>{errors.join(" ")}</ErrorText>
      <fieldset className="packet-form">
        <legend>Pacote simulado</legend>
        <div className="form-grid">
          <LabField
            label="Protocolo do pacote"
            value={packet.protocol}
            onChange={(e) => {
              setPacket({ ...packet, protocol: e.target.value });
              setResult(null);
            }}
          >
            <option value="tcp">TCP</option>
            <option value="udp">UDP</option>
            <option value="icmp">ICMP</option>
          </LabField>
          <LabField
            label="Origem do pacote"
            value={packet.src}
            maxLength="15"
            onChange={(e) => {
              setPacket({ ...packet, src: e.target.value.trim() });
              setResult(null);
            }}
          />
          <LabField
            label="Destino do pacote"
            value={packet.dst}
            maxLength="15"
            onChange={(e) => {
              setPacket({ ...packet, dst: e.target.value.trim() });
              setResult(null);
            }}
          />
          {packet.protocol !== "icmp" && (
            <LabField
              label="Porta de destino do pacote"
              type="number"
              min="1"
              max="65535"
              value={packet.port}
              onChange={(e) => {
                setPacket({ ...packet, port: e.target.value });
                setResult(null);
              }}
            />
          )}
        </div>
      </fieldset>
      <ErrorText>{packetError}</ErrorText>
      <button
        type="button"
        className="primary small"
        disabled={Boolean(errors.length || packetError)}
        onClick={() =>
          setResult(
            evaluate(rules, { ...packet, port: Number(packet.port) }, policy),
          )
        }
      >
        Avaliar pacote
      </button>
      {result && (
        <Results>
          <p className="lab-status" aria-live="polite">
            Decisão:{" "}
            <strong>
              {result.decision === "allow" ? "permitido" : "bloqueado"}
            </strong>{" "}
            {result.rule === null
              ? "pela política padrão (nenhuma regra correspondeu)."
              : `pela regra ${result.rule + 1}.`}
          </p>
          <ol>
            {result.trace.map((t) => (
              <li key={t.index}>
                Regra {t.index + 1}:{" "}
                {t.matched
                  ? "corresponde — a avaliação para aqui."
                  : "não corresponde."}
              </li>
            ))}
          </ol>
        </Results>
      )}
      <Explanation>
        <p>
          A primeira regra que corresponde decide; as seguintes nem são
          avaliadas. Por isso, regras específicas devem vir antes das gerais.
          Experimente subir a regra 2 acima da regra 1 e avaliar o pacote de
          198.51.100.7 para a porta 443.
        </p>
        <p>
          “Negar por padrão” é a prática recomendada: só passa o que foi
          explicitamente permitido. ICMP não tem portas, então uma regra com
          porta nunca corresponde a ICMP. Firewalls reais também acompanham o
          estado das conexões, permitindo automaticamente as respostas.
        </p>
      </Explanation>
    </>
  );
}
