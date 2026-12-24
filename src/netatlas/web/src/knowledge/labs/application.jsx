import { useState } from "react";
import { httpStatusText } from "../../interpret.js";
import {
  dhcpScope,
  dhcpSteps,
  dnsNames,
  httpExchange,
  httpScenarios,
  resolve,
  tlsScenarios,
  tlsSteps,
} from "../lib/application-sims.js";
import {
  ErrorText,
  Explanation,
  KeyValues,
  LabField,
  Results,
  StepList,
  Stepper,
} from "./shared.jsx";

/* ---------- LAB-05 ---------- */

export function DhcpLab() {
  const [network, setNetwork] = useState("192.168.1.0/24");
  const [gateway, setGateway] = useState("192.168.1.1");
  const [dns, setDns] = useState("192.168.1.1");
  const [lease, setLease] = useState("24");
  const [step, setStep] = useState(0);
  let config = null;
  let error = "";
  try {
    config = dhcpScope({ network, gateway, dns, leaseHours: Number(lease) });
  } catch (e) {
    error = e.message;
  }
  const steps = config ? dhcpSteps(config) : [];
  const done = step === steps.length - 1;
  const change = (setter) => (e) => {
    setter(e.target.value);
    setStep(0);
  };
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Rede do escopo"
          value={network}
          maxLength="18"
          onChange={change(setNetwork)}
        />
        <LabField
          label="Gateway oferecido"
          value={gateway}
          maxLength="15"
          onChange={change(setGateway)}
        />
        <LabField
          label="Servidor DNS oferecido"
          value={dns}
          maxLength="15"
          onChange={change(setDns)}
        />
        <LabField
          label="Concessão (horas)"
          type="number"
          min="1"
          max="720"
          value={lease}
          onChange={change(setLease)}
        />
      </div>
      <ErrorText>{error}</ErrorText>
      {config && (
        <>
          <Stepper
            index={step}
            count={steps.length}
            onChange={setStep}
            label="Mensagem"
          />
          <StepList
            steps={steps}
            index={step}
            onSelect={setStep}
            render={(s) => (
              <>
                <strong>{s.name}</strong> ·{" "}
                {s.from === "client"
                  ? "cliente → servidor"
                  : "servidor → cliente"}{" "}
                ·{" "}
                <span className="mono">
                  {s.src} → {s.dst}
                </span>
                <br />
                {s.text}
              </>
            )}
          />
          <Results title="Configuração recebida pelo cliente">
            {done ? (
              <KeyValues
                items={[
                  ["Endereço IP", config.ip],
                  ["Máscara", `${config.mask} (/${config.prefix})`],
                  ["Gateway padrão", config.gateway],
                  ["Servidor DNS", config.dns],
                  ["Concessão", `${config.lease} s (${lease} h)`],
                  ["Renovação (T1)", `${config.t1} s, 50% da concessão`],
                  ["Revinculação (T2)", `${config.t2} s, 87,5% da concessão`],
                ]}
              />
            ) : (
              <p className="empty">
                A configuração só vale depois do DHCPACK. Avance até a última
                mensagem.
              </p>
            )}
          </Results>
          <Explanation>
            <p>
              DHCP usa UDP: o cliente na porta 68 e o servidor na 67. Como o
              cliente ainda não tem endereço, as primeiras mensagens usam origem
              0.0.0.0 e destino broadcast. Em redes com vários segmentos, um
              agente relay no roteador repassa as mensagens ao servidor.
            </p>
            <p>
              Em IPv6, a configuração pode vir do SLAAC (anúncios de roteador)
              e/ou do DHCPv6, que usa as portas UDP 546 e 547.
            </p>
          </Explanation>
        </>
      )}
    </>
  );
}

/* ---------- LAB-08 ---------- */

const dnsRoles = {
  client: "Cliente",
  resolver: "Resolvedor",
  root: "Raiz",
  tld: "TLD",
  auth: "Autoritativo",
};

export function DnsLab() {
  const [name, setName] = useState(dnsNames[0]);
  const [type, setType] = useState("A");
  const [cache, setCache] = useState({});
  const [clock, setClock] = useState(0);
  const [run, setRun] = useState(null);
  const [step, setStep] = useState(0);
  const query = () => {
    const result = resolve(name, type, cache, clock);
    setCache(result.cache);
    setRun(result);
    setStep(0);
  };
  const entries = Object.entries(cache).filter(([, v]) => v.expires > clock);
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Nome"
          value={name}
          onChange={(e) => setName(e.target.value)}
        >
          {dnsNames.map((n) => (
            <option key={n}>{n}</option>
          ))}
        </LabField>
        <LabField
          label="Tipo de registro"
          value={type}
          onChange={(e) => setType(e.target.value)}
        >
          <option value="A">A (IPv4)</option>
          <option value="AAAA">AAAA (IPv6)</option>
        </LabField>
      </div>
      <div className="toolbar">
        <button type="button" className="primary small" onClick={query}>
          Resolver
        </button>
        <button
          type="button"
          className="small"
          onClick={() => setClock((c) => c + 120)}
        >
          Avançar o relógio 120 s
        </button>
        <button
          type="button"
          className="small"
          onClick={() => {
            setCache({});
            setRun(null);
          }}
        >
          Limpar cache
        </button>
        <span className="mono" aria-live="polite">
          Relógio simulado: {clock} s
        </span>
      </div>
      {run && (
        <>
          <p className="lab-status" aria-live="polite">
            {run.fromCache
              ? "Resposta vinda do cache do resolvedor."
              : "Resolução completa a partir da raiz ou do TLD em cache."}{" "}
            Resposta: <span className="mono">{run.answer}</span>
          </p>
          <Stepper index={step} count={run.steps.length} onChange={setStep} />
          <StepList
            steps={run.steps}
            index={step}
            onSelect={setStep}
            render={(s) => (
              <>
                <strong>
                  {dnsRoles[s.from]}
                  {s.from !== s.to && ` → ${dnsRoles[s.to]}`}
                </strong>
                : {s.text}
              </>
            )}
          />
        </>
      )}
      <Results title="Cache do resolvedor">
        {entries.length ? (
          <table className="compact">
            <caption>Entradas válidas no cache do resolvedor</caption>
            <thead>
              <tr>
                <th scope="col">Chave</th>
                <th scope="col">Valor</th>
                <th scope="col">TTL restante</th>
              </tr>
            </thead>
            <tbody>
              {entries.map(([key, v]) => (
                <tr key={key}>
                  <td className="mono">{key}</td>
                  <td className="mono">{v.value}</td>
                  <td>{v.expires - clock} s</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="empty">Cache vazio.</p>
        )}
      </Results>
      <Explanation>
        <p>
          O cliente faz uma consulta recursiva; o resolvedor faz consultas
          iterativas, seguindo as referências da raiz ao TLD e ao autoritativo.
          Cada resposta tem um TTL: enquanto ele não expira, consultas iguais
          são respondidas do cache, mais rápido e sem carga nos servidores.
        </p>
        <p>
          Avance o relógio além do TTL de {name} e resolva de novo: o registro
          expirou, mas os servidores do TLD continuam em cache (TTL longo), por
          isso a raiz não é consultada. DNS usa normalmente UDP na porta 53 e
          TCP para respostas grandes.
        </p>
      </Explanation>
    </>
  );
}

/* ---------- LAB-11 ---------- */

export function HttpLab() {
  const [method, setMethod] = useState("GET");
  const [path, setPath] = useState("/index.html");
  const [status, setStatus] = useState("200");
  let exchange = null;
  let error = "";
  try {
    exchange = httpExchange({ method, path, status: Number(status) });
  } catch (e) {
    error = e.message;
  }
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Método"
          value={method}
          onChange={(e) => setMethod(e.target.value)}
        >
          {["GET", "HEAD", "POST", "PUT", "DELETE"].map((m) => (
            <option key={m}>{m}</option>
          ))}
        </LabField>
        <LabField
          label="Caminho da URL"
          value={path}
          maxLength="60"
          onChange={(e) => setPath(e.target.value)}
        />
        <LabField
          label="Cenário de resposta"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          {Object.entries(httpScenarios).map(([code, s]) => (
            <option key={code} value={code}>
              {code} {s.reason}
            </option>
          ))}
        </LabField>
      </div>
      <ErrorText>{error}</ErrorText>
      {exchange && (
        <>
          <div className="grid-halves">
            <figure className="http-message">
              <figcaption>Requisição (cliente → servidor)</figcaption>
              <pre tabIndex="0">{exchange.request}</pre>
            </figure>
            <figure className="http-message">
              <figcaption>Resposta (servidor → cliente)</figcaption>
              <pre tabIndex="0">{exchange.response}</pre>
            </figure>
          </div>
          <Results>
            <KeyValues
              items={[
                ["URL completa", `https://www.example.com${path}`],
                [
                  "Método seguro (não altera estado)",
                  exchange.safe ? "Sim" : "Não",
                ],
                ["Método idempotente", exchange.idempotent ? "Sim" : "Não"],
                ["Código", `${status} ${exchange.scenario.reason}`],
              ]}
            />
            <p>{exchange.scenario.text}</p>
            <p className="footnote">{httpStatusText(Number(status))}</p>
          </Results>
          <Explanation>
            <p>
              A primeira linha da requisição traz método, caminho e versão; a da
              resposta traz versão, código e frase. Cabeçalhos são pares nome:
              valor; uma linha vazia separa o corpo. HEAD pede apenas os
              cabeçalhos de um GET.
            </p>
            <p>
              Em HTTPS, essas mesmas mensagens trafegam dentro de uma sessão
              TLS. No HTTP/2 e no HTTP/3, a semântica é a mesma, mas o formato
              no fio é binário, em quadros; o HTTP/3 roda sobre QUIC, que usa
              UDP.
            </p>
          </Explanation>
        </>
      )}
    </>
  );
}

/* ---------- LAB-12 ---------- */

export function TlsLab() {
  const [scenario, setScenario] = useState("valid");
  const [step, setStep] = useState(0);
  const steps = tlsSteps(scenario);
  const last = steps[steps.length - 1];
  const done = step === steps.length - 1;
  const failed = steps.some((s) => s.failed);
  return (
    <>
      <p className="simulation-notice">
        <strong>Não é uma conexão TLS real.</strong> Nenhuma chave é gerada e
        nenhum certificado é validado; o laboratório mostra a ordem e o
        significado das mensagens do TLS 1.3. Para um teste real, use o
        experimento de verificação TLS.
      </p>
      <LabField
        label="Situação do certificado do servidor"
        value={scenario}
        onChange={(e) => {
          setScenario(e.target.value);
          setStep(0);
        }}
      >
        {Object.entries(tlsScenarios).map(([key, s]) => (
          <option key={key} value={key}>
            {s.label}
          </option>
        ))}
      </LabField>
      <Stepper
        index={step}
        count={steps.length}
        onChange={setStep}
        label="Mensagem"
      />
      <StepList
        steps={steps}
        index={step}
        onSelect={setStep}
        render={(s) => (
          <>
            <strong>
              {s.from === "client"
                ? "Cliente"
                : s.from === "server"
                  ? "Servidor"
                  : "Ambos"}{" "}
              · {s.label}
            </strong>
            {s.failed && " (falha)"}: {s.text}
          </>
        )}
      />
      <Results>
        {done ? (
          <p className="lab-status" aria-live="polite">
            {failed
              ? `Conexão interrompida na validação do certificado. ${last.text}`
              : "Canal protegido estabelecido: os dados da aplicação seguem cifrados e autenticados."}
          </p>
        ) : (
          <p className="empty">
            Avance até a última etapa para ver o resultado.
          </p>
        )}
      </Results>
      <Explanation>
        <p>
          Mensagens entre chaves ({"{…}"}) já vão cifradas: no TLS 1.3, só o
          ClientHello e o ServerHello trafegam abertos. O acordo de chaves
          efêmero dá sigilo futuro: obter depois a chave privada do servidor não
          decifra sessões passadas.
        </p>
        <p>
          A validação do certificado é o que impede um intermediário de se
          passar pelo servidor. Ignorar um alerta de certificado desfaz essa
          proteção.
        </p>
      </Explanation>
    </>
  );
}
