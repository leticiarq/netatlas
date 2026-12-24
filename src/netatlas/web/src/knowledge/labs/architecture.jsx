import { useState } from "react";
import { osiLayers } from "../content/layers.js";
import { LayersDiagram } from "../diagrams/LayersDiagram.jsx";
import { PduStack } from "../diagrams/EncapsulationDiagram.jsx";
import {
  MAX_MESSAGE_BYTES,
  bitsPreview,
  encapsulate,
  hexPreview,
} from "../lib/encapsulation.js";
import {
  ErrorText,
  Explanation,
  LabField,
  Results,
  Stepper,
} from "./shared.jsx";

export function OsiLab() {
  const [layer, setLayer] = useState(7);
  const current = osiLayers.find((l) => l.n === layer);
  return (
    <>
      <LayersDiagram value={layer} onChange={setLayer} />
      <Explanation>
        <p>
          A camada {current.n} ({current.name}) trabalha com{" "}
          <strong>{current.pdu.toLowerCase()}</strong>. Ela oferece serviço à
          camada de cima e usa o serviço da camada de baixo; por isso, cada
          camada só precisa conhecer o próprio cabeçalho.
        </p>
        <p>
          O OSI é um modelo de referência com sete camadas; a Internet segue a
          arquitetura TCP/IP, em que aplicação, apresentação e sessão formam uma
          só camada de aplicação. Kurose e Ross usam cinco camadas, separando
          enlace e física.
        </p>
        <p>
          <a href={`#learning/${current.article}`}>
            Ler o conteúdo sobre esta camada
          </a>
        </p>
      </Explanation>
    </>
  );
}

export function EncapsulationLab() {
  const [message, setMessage] = useState("Olá, rede!");
  const [transport, setTransport] = useState("tcp");
  const [direction, setDirection] = useState("send");
  const [step, setStep] = useState(0);
  const [header, setHeader] = useState(null);
  let model = null;
  let error = "";
  try {
    model = encapsulate(message, transport);
  } catch (e) {
    error = e.message;
  }
  const order = model
    ? direction === "send"
      ? [0, 1, 2, 3, 4]
      : [4, 3, 2, 1, 0]
    : [];
  const current = model ? model.steps[order[step]] : null;
  const shownHeader = current?.parts.find((p) => p.key === header && p.fields);
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Mensagem da aplicação"
          value={message}
          maxLength={MAX_MESSAGE_BYTES}
          onChange={(e) => {
            setMessage(e.target.value);
            setHeader(null);
          }}
        />
        <LabField
          label="Transporte"
          value={transport}
          onChange={(e) => {
            setTransport(e.target.value);
            setHeader(null);
          }}
        >
          <option value="tcp">TCP (segmento)</option>
          <option value="udp">UDP (datagrama)</option>
        </LabField>
        <LabField
          label="Sentido"
          value={direction}
          onChange={(e) => {
            setDirection(e.target.value);
            setStep(0);
            setHeader(null);
          }}
        >
          <option value="send">Envio: encapsulamento</option>
          <option value="receive">Recepção: desencapsulamento</option>
        </LabField>
      </div>
      <ErrorText>{error}</ErrorText>
      {model && (
        <>
          <Stepper
            index={step}
            count={5}
            onChange={(i) => {
              setStep(i);
              setHeader(null);
            }}
          />
          <PduStack
            model={model}
            current={order[step]}
            reverse={direction === "receive"}
          />
          <Results>
            <p>
              <strong>
                {current.layer} · {current.unit} · {current.size} bytes
              </strong>
            </p>
            <p>{direction === "send" ? current.explain : current.receive}</p>
            {current.parts.some((p) => p.fields) && (
              <div
                className="segmented"
                role="group"
                aria-label="Cabeçalhos desta etapa"
              >
                {current.parts
                  .filter((p) => p.fields)
                  .map((p) => (
                    <button
                      type="button"
                      key={p.key}
                      className="small"
                      aria-pressed={header === p.key}
                      onClick={() => setHeader(p.key)}
                    >
                      Ver {p.name}
                    </button>
                  ))}
              </div>
            )}
            {shownHeader && (
              <div className="table-scroll" aria-live="polite">
                <table className="compact">
                  <caption>
                    {shownHeader.name} ({shownHeader.size} bytes):{" "}
                    {shownHeader.role}
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Campo</th>
                      <th scope="col">Valor de exemplo</th>
                      <th scope="col">Função</th>
                    </tr>
                  </thead>
                  <tbody>
                    {shownHeader.fields.map(([name, value, role]) => (
                      <tr key={name}>
                        <td>{name}</td>
                        <td className="mono">{value}</td>
                        <td>{role}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {current.layer === "Aplicação" && (
              <p className="mono small-text">
                Bytes (hex): {hexPreview(message)}
              </p>
            )}
            {current.layer === "Física" && (
              <p className="mono small-text">
                Primeiros bits dos dados: {bitsPreview(message)} …
              </p>
            )}
          </Results>
          <Explanation>
            <p>
              A mensagem de {model.data} bytes vira um quadro de {model.frame}{" "}
              bytes: {model.frame - model.data} bytes são cabeçalhos, trailer
              {model.padding ? " e preenchimento" : ""}. Na recepção, cada
              camada lê e remove apenas o próprio cabeçalho, usando um campo
              dele (EtherType, Protocolo, porta) para saber a quem entregar o
              conteúdo.
            </p>
            <p>
              Valores de endereços e portas são de exemplo. O MAC de destino é o
              do próximo nó (por exemplo, o gateway), enquanto o IP de destino é
              o do destinatário final.
            </p>
          </Explanation>
        </>
      )}
    </>
  );
}
