import { useState } from "react";
import { useAction } from "../../components.jsx";
import { calculate, groupBits } from "../lib/subnet.js";
import {
  arpHosts,
  arpRemote,
  arpSteps,
  natInbound,
  natOutbound,
  natPublicIp,
} from "../lib/network-sims.js";
import {
  ErrorText,
  Explanation,
  KeyValues,
  LabField,
  Results,
  StepList,
  Stepper,
} from "./shared.jsx";

/* ---------- LAB-03 ---------- */

const compared = [
  ["cidr", "cidr", "Rede"],
  ["netmask", "netmask", "Máscara"],
  ["broadcast", "broadcast", "Broadcast"],
  ["firstHost", "first_host", "Primeiro host"],
  ["lastHost", "last_host", "Último host"],
  ["total", "total_addresses", "Total de endereços"],
  ["hosts", "host_count", "Hosts utilizáveis"],
];

function BinaryView({ result }) {
  const groups = groupBits(result.binary, result.version);
  let position = 0;
  return (
    <figure className="binary-view">
      <figcaption>
        Representação binária de {result.address}: {result.prefix} bits de rede
        (sublinhados, marcados com R) e {result.hostBits} bits de host (marcados
        com H).
      </figcaption>
      <div className="binary-groups" aria-hidden="true">
        {groups.map((group, g) => (
          <span key={g} className="binary-group">
            {[...group].map((bit, i) => {
              const network = position++ < result.prefix;
              return (
                <span key={i} className={network ? "bit-net" : "bit-host"}>
                  {bit}
                </span>
              );
            })}
          </span>
        ))}
      </div>
      <p className="mono small-text">
        <span className="sr-only">Bits de rede: </span>R:{" "}
        {result.networkBits || "(nenhum)"}
        <br />
        <span className="sr-only">Bits de host: </span>H:{" "}
        {result.hostBitsValue || "(nenhum)"}
      </p>
    </figure>
  );
}

export function SubnetLab() {
  const [address, setAddress] = useState("192.0.2.130");
  const [prefix, setPrefix] = useState("26");
  const engine = useAction();
  let result = null;
  let error = "";
  try {
    result = calculate(address, prefix);
  } catch (e) {
    error = e.message;
  }
  const remote = engine.value?.data;
  const sameInput = remote && result && remote.cidr === result.cidr;
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Endereço IPv4 ou IPv6"
          value={address}
          maxLength="45"
          onChange={(e) => {
            setAddress(e.target.value);
            engine.reset();
          }}
          hint="Também aceita a forma endereço/prefixo."
        />
        <LabField
          label="Prefixo ou máscara IPv4"
          value={prefix}
          maxLength="15"
          onChange={(e) => {
            setPrefix(e.target.value);
            engine.reset();
          }}
          hint="Por exemplo 26 ou 255.255.255.192."
        />
      </div>
      <ErrorText>{error}</ErrorText>
      {result && (
        <>
          <BinaryView result={result} />
          <Results>
            <KeyValues
              items={[
                ["Rede", result.cidr],
                ["Máscara", result.netmask],
                [
                  "Broadcast",
                  result.broadcast ??
                    (result.version === 6
                      ? "Não existe em IPv6"
                      : "Não se aplica a /31 e /32"),
                ],
                [
                  "Intervalo de endereços",
                  `${result.firstAddress} – ${result.lastAddress}`,
                ],
                [
                  "Primeiro e último host",
                  `${result.firstHost} – ${result.lastHost}`,
                ],
                [
                  "Total de endereços",
                  `2^${result.hostBits} = ${BigInt(result.total).toLocaleString("pt-BR")}`,
                ],
                [
                  "Hosts utilizáveis",
                  BigInt(result.hosts).toLocaleString("pt-BR"),
                ],
              ]}
            />
            <button
              type="button"
              className="small"
              disabled={engine.busy}
              onClick={() =>
                engine.run("/addressing/subnet", { network: result.cidr })
              }
            >
              {engine.busy ? "Consultando o motor…" : "Conferir com o motor"}
            </button>
            <p className="footnote">
              Usa a calculadora real do servidor (/addressing/subnet), sem
              tráfego de rede. O cálculo fica salvo no histórico.
            </p>
            <ErrorText>{engine.error}</ErrorText>
            {sameInput && (
              <div className="table-scroll" aria-live="polite">
                <table className="compact">
                  <caption>
                    Comparação entre o laboratório e o motor NetAtlas
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Propriedade</th>
                      <th scope="col">Laboratório</th>
                      <th scope="col">Motor</th>
                      <th scope="col">Resultado</th>
                    </tr>
                  </thead>
                  <tbody>
                    {compared.map(([local, key, label]) => {
                      const mine = result[local] ?? "—";
                      const theirs =
                        remote[key] === null || remote[key] === undefined
                          ? "—"
                          : String(remote[key]);
                      return (
                        <tr key={key}>
                          <td>{label}</td>
                          <td className="mono">{mine}</td>
                          <td className="mono">{theirs}</td>
                          <td>
                            {String(mine) === theirs ? "Confere" : "Diverge"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </Results>
          <Explanation>
            <p>
              O prefixo /{result.prefix} fixa os primeiros {result.prefix} bits
              como rede. Zerando os {result.hostBits} bits de host obtém-se o
              endereço de rede; preenchendo-os com 1, o último endereço
              {result.version === 4 ? " (o broadcast, quando existe)" : ""}.
            </p>
            <p>
              {result.version === 4
                ? "Em IPv4, a rede e o broadcast não são atribuídos a hosts, exceto em /31 (enlaces ponto a ponto, RFC 3021) e /32."
                : "IPv6 não tem broadcast. Como no motor NetAtlas, o primeiro endereço (anycast de roteador da sub-rede) não é contado como host, exceto em /127 e /128. Sub-redes de LAN IPv6 normalmente são /64."}
            </p>
          </Explanation>
        </>
      )}
    </>
  );
}

/* ---------- LAB-04 ---------- */

const sources = arpHosts.filter((h) => h.id !== "gw");

export function ArpLab() {
  const [from, setFrom] = useState("pc1");
  const [to, setTo] = useState("192.0.2.20");
  const [table, setTable] = useState({});
  const [run, setRun] = useState(null);
  const [step, setStep] = useState(0);
  const targets = [...arpHosts.filter((h) => h.id !== from), arpRemote];
  const start = () => {
    const result = arpSteps(from, to, table);
    setRun(result);
    setStep(0);
    setTable(result.table);
  };
  const active = run?.steps[step];
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Origem"
          value={from}
          onChange={(e) => {
            setFrom(e.target.value);
            setTable({});
            setRun(null);
            if (e.target.value === arpHosts.find((h) => h.ip === to)?.id)
              setTo(arpRemote.ip);
          }}
        >
          {sources.map((h) => (
            <option key={h.id} value={h.id}>
              {h.name} ({h.ip})
            </option>
          ))}
        </LabField>
        <LabField
          label="Destino"
          value={to}
          onChange={(e) => setTo(e.target.value)}
        >
          {targets.map((h) => (
            <option key={h.ip} value={h.ip}>
              {h.name} ({h.ip})
            </option>
          ))}
        </LabField>
      </div>
      <div className="toolbar">
        <button type="button" className="primary small" onClick={start}>
          Enviar pacote
        </button>
        <button
          type="button"
          className="small"
          onClick={() => {
            setTable({});
            setRun(null);
          }}
        >
          Limpar tabela ARP
        </button>
      </div>
      <ul
        className="device-row"
        aria-label="Rede local 192.0.2.0/24 ligada a um switch"
      >
        {arpHosts.map((h) => {
          const role =
            active?.from === h.id || (active?.kind === "frame" && h.id === from)
              ? "envia"
              : active?.to === h.id || (active?.to === "all" && h.id !== from)
                ? "recebe"
                : null;
          return (
            <li
              key={h.id}
              className={
                role
                  ? `is-${role === "envia" ? "sending" : "receiving"}`
                  : undefined
              }
            >
              <strong>{h.name}</strong>
              <span className="mono">{h.ip}</span>
              <span className="mono">{h.mac}</span>
              {role && <em>{role}</em>}
            </li>
          );
        })}
        <li className="remote">
          <strong>{arpRemote.name}</strong>
          <span className="mono">{arpRemote.ip}</span>
          <span>fora da LAN, atrás do roteador</span>
        </li>
      </ul>
      {run && (
        <>
          <Stepper index={step} count={run.steps.length} onChange={setStep} />
          <StepList steps={run.steps} index={step} onSelect={setStep} />
        </>
      )}
      <Results title="Tabela ARP da origem">
        {Object.keys(table).length ? (
          <table className="compact">
            <caption>
              Tabela ARP de {arpHosts.find((h) => h.id === from).name}
            </caption>
            <thead>
              <tr>
                <th scope="col">Endereço IP</th>
                <th scope="col">Endereço MAC</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(table).map(([ip, mac]) => (
                <tr key={ip}>
                  <td className="mono">{ip}</td>
                  <td className="mono">{mac}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="empty">
            Tabela vazia. Envie um pacote para preenchê-la.
          </p>
        )}
      </Results>
      <Explanation>
        <p>
          O ARP só resolve endereços da própria sub-rede. Para um destino na
          Internet, a origem descobre o MAC do gateway: o IP de destino do
          pacote continua sendo o do servidor remoto. Envie de novo para o mesmo
          destino e veja que a tabela evita uma nova consulta.
        </p>
        <p>
          Em IPv6, a mesma função é feita pelo NDP, com mensagens ICMPv6
          Neighbor Solicitation e Neighbor Advertisement enviadas a um endereço
          multicast, não broadcast.
        </p>
      </Explanation>
    </>
  );
}

/* ---------- LAB-14 ---------- */

const insideHosts = ["192.168.0.10", "192.168.0.11", "192.168.0.12"];
const outside = [
  ["198.51.100.20", 443, "tcp", "Servidor web (TCP 443)"],
  ["203.0.113.53", 53, "udp", "Servidor DNS (UDP 53)"],
];

export function NatLab() {
  const [host, setHost] = useState(insideHosts[0]);
  const [remote, setRemote] = useState(0);
  const [table, setTable] = useState([]);
  const [log, setLog] = useState([]);
  const [port, setPort] = useState(50000);
  const [remoteIp, remotePort, protocol] = outside[remote];
  const send = () => {
    const packet = {
      insideIp: host,
      insidePort: port,
      remoteIp,
      remotePort,
      protocol,
    };
    const result = natOutbound(table, packet);
    setTable(result.table);
    setPort((p) => p + 1);
    setLog((l) => [
      `Saída: ${host}:${port} → ${remoteIp}:${remotePort} (${protocol.toUpperCase()}) foi traduzido para ${natPublicIp}:${result.entry.publicPort} → ${remoteIp}:${remotePort}${result.created ? "; nova entrada na tabela." : "."}`,
      ...l,
    ]);
  };
  const reply = (entry) => {
    const found = natInbound(table, entry);
    setLog((l) => [
      `Retorno: ${entry.remoteIp}:${entry.remotePort} → ${natPublicIp}:${entry.publicPort} corresponde à entrada e é entregue a ${found.insideIp}:${found.insidePort}.`,
      ...l,
    ]);
  };
  const unsolicited = () => {
    const found = natInbound(table, {
      publicPort: 45555,
      remoteIp: "192.0.2.99",
      remotePort: 4444,
      protocol: "tcp",
    });
    setLog((l) => [
      found
        ? "Inesperado: havia entrada."
        : `Entrada não solicitada: 192.0.2.99:4444 → ${natPublicIp}:45555 não corresponde a nenhuma entrada e é descartado.`,
      ...l,
    ]);
  };
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Host interno (endereço privado)"
          value={host}
          onChange={(e) => setHost(e.target.value)}
        >
          {insideHosts.map((h) => (
            <option key={h}>{h}</option>
          ))}
        </LabField>
        <LabField
          label="Destino externo"
          value={remote}
          onChange={(e) => setRemote(Number(e.target.value))}
        >
          {outside.map(([ip, , , label], i) => (
            <option key={ip} value={i}>
              {label} {ip}
            </option>
          ))}
        </LabField>
      </div>
      <div className="toolbar">
        <button type="button" className="primary small" onClick={send}>
          Enviar conexão para fora
        </button>
        <button type="button" className="small" onClick={unsolicited}>
          Simular pacote externo não solicitado
        </button>
      </div>
      <Results title="Tabela de tradução (PAT)">
        {table.length ? (
          <div className="table-scroll">
            <table className="compact">
              <caption>Tabela de tradução do roteador NAT</caption>
              <thead>
                <tr>
                  <th scope="col">Protocolo</th>
                  <th scope="col">Interno</th>
                  <th scope="col">Público</th>
                  <th scope="col">Remoto</th>
                  <th scope="col">Retorno</th>
                </tr>
              </thead>
              <tbody>
                {table.map((e) => (
                  <tr key={e.publicPort}>
                    <td>{e.protocol.toUpperCase()}</td>
                    <td className="mono">
                      {e.insideIp}:{e.insidePort}
                    </td>
                    <td className="mono">
                      {e.publicIp}:{e.publicPort}
                    </td>
                    <td className="mono">
                      {e.remoteIp}:{e.remotePort}
                    </td>
                    <td>
                      <button
                        type="button"
                        className="small"
                        onClick={() => reply(e)}
                      >
                        Enviar resposta
                        <span className="sr-only">
                          {" "}
                          para a porta {e.publicPort}
                        </span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="empty">Nenhuma entrada. Envie uma conexão para fora.</p>
        )}
        {log.length > 0 && (
          <ol
            className="event-log"
            aria-label="Registro de traduções, mais recente primeiro"
            aria-live="polite"
          >
            {log.map((line, i) => (
              <li key={log.length - i}>{line}</li>
            ))}
          </ol>
        )}
      </Results>
      <Explanation>
        <p>
          O roteador troca o endereço privado (RFC 1918) pelo público{" "}
          {natPublicIp} e, para distinguir conexões que compartilham esse IP,
          também a porta de origem: isso é PAT (ou NAPT). A resposta só volta ao
          host certo porque a tabela guarda a associação.
        </p>
        <p>
          Pacotes de fora sem entrada correspondente são descartados. Isso
          dificulta conexões iniciadas de fora, mas NAT não é um firewall: a
          filtragem deve ser feita por regras explícitas.
        </p>
      </Explanation>
    </>
  );
}
