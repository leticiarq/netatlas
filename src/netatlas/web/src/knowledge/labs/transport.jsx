import { useState } from "react";
import { handshake, transfer } from "../lib/transport-sims.js";
import {
  ErrorText,
  Explanation,
  LabField,
  Results,
  Stepper,
  num,
} from "./shared.jsx";

/* ---------- LAB-06 ---------- */

export function HandshakeLab() {
  const [client, setClient] = useState("1000");
  const [server, setServer] = useState("5000");
  const [step, setStep] = useState(0);
  let steps = null;
  let error = "";
  try {
    steps = handshake(Number(client), Number(server));
  } catch (e) {
    error = e.message;
  }
  const current = steps?.[step];
  return (
    <>
      <div className="form-grid">
        <LabField
          label="ISN do cliente"
          type="number"
          min="0"
          max="4294967295"
          value={client}
          onChange={(e) => setClient(e.target.value)}
          hint="Número de sequência inicial; na prática é aleatório (RFC 9293)."
        />
        <LabField
          label="ISN do servidor"
          type="number"
          min="0"
          max="4294967295"
          value={server}
          onChange={(e) => setServer(e.target.value)}
        />
      </div>
      <ErrorText>{error}</ErrorText>
      {steps && (
        <>
          <Stepper
            index={step}
            count={steps.length}
            onChange={setStep}
            label="Mensagem"
          />
          <div className="table-scroll">
            <table className="compact handshake-table">
              <caption>Segmentos trocados entre cliente e servidor</caption>
              <thead>
                <tr>
                  <th scope="col">#</th>
                  <th scope="col">Fase</th>
                  <th scope="col">Sentido</th>
                  <th scope="col">Flags</th>
                  <th scope="col">seq</th>
                  <th scope="col">ack</th>
                  <th scope="col">Dados</th>
                </tr>
              </thead>
              <tbody>
                {steps.map((s, i) => (
                  <tr
                    key={i}
                    className={
                      i === step
                        ? "is-current"
                        : i > step
                          ? "is-future"
                          : undefined
                    }
                    aria-current={i === step ? "step" : undefined}
                  >
                    <td>
                      <button
                        type="button"
                        className="link-button"
                        onClick={() => setStep(i)}
                      >
                        {i + 1}
                        <span className="sr-only"> (selecionar)</span>
                      </button>
                    </td>
                    <td>{s.phase}</td>
                    <td>
                      {s.from === "client"
                        ? "Cliente → Servidor"
                        : "Servidor → Cliente"}
                    </td>
                    <td className="mono">{s.flags.join(", ")}</td>
                    <td className="mono">{s.seq}</td>
                    <td className="mono">{s.ack ?? "—"}</td>
                    <td>{s.len ? `${s.len} bytes` : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Results>
            <div className="state-pair" aria-live="polite">
              <div>
                <span>Estado do cliente</span>
                <strong className="mono">{current.client}</strong>
              </div>
              <div>
                <span>Estado do servidor</span>
                <strong className="mono">{current.server}</strong>
              </div>
            </div>
            <p>{current.text}</p>
          </Results>
          <Explanation>
            <p>
              O ack sempre indica o <strong>próximo byte esperado</strong>. SYN
              e FIN ocupam um número de sequência cada, embora não levem dados;
              ACKs puros não ocupam. O encerramento é feito em cada sentido de
              forma independente, por isso costuma ter quatro segmentos (dois
              podem ser combinados).
            </p>
            <p>
              Se o servidor não tivesse processo na porta, responderia ao SYN
              com RST, e o NetAtlas mostraria a conexão como recusada.
            </p>
          </Explanation>
        </>
      )}
    </>
  );
}

/* ---------- LAB-07 ---------- */

function Timeline({ result, protocol }) {
  return (
    <ol
      className="segment-timeline"
      aria-label={`Linha do tempo ${protocol.toUpperCase()}`}
    >
      {result.segments.map((s) => (
        <li key={s.n}>
          <span className="segment-n">Seg. {s.n}</span>
          <span className="segment-attempts">
            {s.attempts.map((a, i) => (
              <span
                key={i}
                className={`attempt ${a.data === "lost" ? "lost" : a.ack === "lost" ? "ack-lost" : "ok"}`}
              >
                {a.data === "lost"
                  ? "dados perdidos"
                  : protocol === "udp"
                    ? "entregue"
                    : a.ack === "lost"
                      ? "entregue, ACK perdido"
                      : "entregue, ACK recebido"}
              </span>
            ))}
          </span>
        </li>
      ))}
    </ol>
  );
}

export function TcpUdpLab() {
  const [count, setCount] = useState("10");
  const [loss, setLoss] = useState("20");
  const [delay, setDelay] = useState("50");
  const [seed, setSeed] = useState("1");
  const [protocol, setProtocol] = useState("tcp");
  let both = null;
  let error = "";
  try {
    const params = {
      count: Number(count),
      loss: Number(loss) / 100,
      delay: Number(delay),
      seed: Number(seed),
    };
    both = {
      tcp: transfer({ ...params, protocol: "tcp" }),
      udp: transfer({ ...params, protocol: "udp" }),
    };
  } catch (e) {
    error = e.message;
  }
  const rows = [
    ["Transmissões de dados", (r) => r.totals.sent],
    ["Segmentos recebidos (sem duplicatas)", (r) => r.totals.received],
    ["Perdas de dados", (r) => r.totals.lost],
    ["ACKs enviados", (r) => r.totals.acks],
    ["ACKs perdidos", (r) => r.totals.acksLost],
    ["Retransmissões", (r) => r.totals.retransmissions],
    ["Duplicatas descartadas", (r) => r.totals.duplicates],
    ["Entregues à aplicação", (r) => `${r.delivered.length} de ${count}`],
    ["Tempo estimado", (r) => `${num(r.totals.time, 0)} ms`],
  ];
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Quantidade de segmentos"
          type="number"
          min="1"
          max="40"
          value={count}
          onChange={(e) => setCount(e.target.value)}
        />
        <LabField
          label="Perda simulada (%)"
          type="number"
          min="0"
          max="90"
          value={loss}
          onChange={(e) => setLoss(e.target.value)}
        />
        <LabField
          label="Atraso em um sentido (ms)"
          type="number"
          min="0"
          max="2000"
          value={delay}
          onChange={(e) => setDelay(e.target.value)}
        />
        <LabField
          label="Semente"
          type="number"
          min="1"
          max="9999"
          value={seed}
          onChange={(e) => setSeed(e.target.value)}
          hint="A mesma semente reproduz as mesmas perdas."
        />
        <LabField
          label="Protocolo detalhado"
          value={protocol}
          onChange={(e) => setProtocol(e.target.value)}
        >
          <option value="tcp">TCP</option>
          <option value="udp">UDP</option>
        </LabField>
      </div>
      <ErrorText>{error}</ErrorText>
      {both && (
        <>
          <Results>
            <div className="table-scroll">
              <table className="compact">
                <caption>
                  Comparação entre TCP e UDP com os mesmos parâmetros
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Medida</th>
                    <th scope="col">TCP</th>
                    <th scope="col">UDP</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map(([label, get]) => (
                    <tr key={label}>
                      <td>{label}</td>
                      <td>{get(both.tcp)}</td>
                      <td>{get(both.udp)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <h4>Linha do tempo do {protocol.toUpperCase()}</h4>
            <Timeline result={both[protocol]} protocol={protocol} />
            <p>
              Ordem de entrega à aplicação ({protocol.toUpperCase()}):{" "}
              <span className="mono">
                {both[protocol].delivered.join(", ") || "nenhum segmento"}
              </span>
              {protocol === "udp" &&
                both.udp.delivered.length < Number(count) &&
                " — há lacunas: os segmentos perdidos nunca chegam."}
              {protocol === "tcp" &&
                both.tcp.gaveUp &&
                " — o remetente desistiu depois de 8 tentativas; um TCP real encerraria a conexão."}
            </p>
          </Results>
          <Explanation>
            <p>
              <strong>Modelo simplificado:</strong> o TCP aqui é de
              para-e-espera (um segmento por vez, timeout fixo de 4 × atraso) e
              cada mensagem se perde de forma independente. Um TCP real envia
              vários segmentos por janela, ajusta o timeout pelo RTT medido e
              usa ACKs cumulativos e retransmissão rápida.
            </p>
            <p>
              O TCP entrega tudo, em ordem, ao custo de retransmissões e mais
              tempo. O UDP não confirma nem retransmite: entrega o que chega.
              Aplicações sobre UDP podem implementar a própria confiabilidade,
              como faz o QUIC, ou preferir dados novos a dados atrasados, como
              voz e vídeo em tempo real.
            </p>
          </Explanation>
        </>
      )}
    </>
  );
}
