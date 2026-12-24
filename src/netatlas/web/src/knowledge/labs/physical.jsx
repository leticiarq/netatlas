import { useState } from "react";
import {
  analog,
  formatRate,
  manchester,
  nrz,
  nyquist,
  parseBits,
  ratioToDb,
  shannon,
  transitions,
} from "../lib/physical.js";
import { delays, formatSeconds } from "../lib/performance.js";
import {
  ErrorText,
  Explanation,
  KeyValues,
  LabField,
  Results,
  num,
} from "./shared.jsx";

/* ---------- LAB-17 ---------- */

function Waveform({ levels, bits, label }) {
  const width = levels.length * 10;
  const y = (v) => (v > 0 ? 8 : 32);
  let d = `M 0 ${y(levels[0])}`;
  levels.forEach((v, i) => {
    d += ` L ${i * 10} ${y(v)} L ${(i + 1) * 10} ${y(v)}`;
  });
  return (
    <svg
      className="waveform"
      viewBox={`0 0 ${width} 50`}
      preserveAspectRatio="none"
      role="img"
      aria-label={label}
    >
      {bits.map((_, i) => (
        <line
          key={i}
          className="bit-boundary"
          x1={i * 20}
          y1="0"
          x2={i * 20}
          y2="40"
        />
      ))}
      <path d={d} className="wave" />
      {bits.map((b, i) => (
        <text key={i} x={i * 20 + 10} y="48" textAnchor="middle">
          {b}
        </text>
      ))}
    </svg>
  );
}

function AnalogPlot({ samples, amplitude }) {
  const max = Math.max(amplitude * 1.6, 1);
  const point = (s, key) =>
    `${(s.t * 100).toFixed(2)},${(50 - (s[key] / max) * 45).toFixed(2)}`;
  return (
    <svg
      className="analog-plot"
      viewBox="0 0 100 100"
      preserveAspectRatio="none"
      role="img"
      aria-label="Sinal analógico: curva ideal tracejada e sinal com ruído em linha contínua"
    >
      <line x1="0" y1="50" x2="100" y2="50" className="axis-line" />
      <polyline
        className="wave-clean"
        points={samples.map((s) => point(s, "clean")).join(" ")}
      />
      <polyline
        className="wave"
        points={samples.map((s) => point(s, "value")).join(" ")}
      />
    </svg>
  );
}

export function PhysicalLab() {
  const [bits, setBits] = useState("10110010");
  const [amplitude, setAmplitude] = useState("1");
  const [frequency, setFrequency] = useState("3");
  const [phase, setPhase] = useState("0");
  const [noise, setNoise] = useState("0.1");
  const [bandwidth, setBandwidth] = useState("3100");
  const [levels, setLevels] = useState("2");
  const [snr, setSnr] = useState("30");
  let parsed = null;
  let bitError = "";
  try {
    parsed = parseBits(bits);
  } catch (e) {
    bitError = e.message;
  }
  const samples = analog({
    amplitude: Math.min(5, Math.max(0, Number(amplitude) || 0)),
    frequency: Math.min(10, Math.max(1, Number(frequency) || 1)),
    phaseDeg: Number(phase) || 0,
    noise: Math.min(2, Math.max(0, Number(noise) || 0)),
  });
  let capacity = null;
  let capacityError = "";
  try {
    capacity = {
      nyquist: nyquist(Number(bandwidth), Number(levels)),
      shannon: shannon(Number(bandwidth), Number(snr)),
    };
  } catch (e) {
    capacityError = e.message;
  }
  const snrRatio = 10 ** (Number(snr) / 10);
  const noisePower = (Number(noise) || 0) ** 2;
  return (
    <>
      <h3>Sinais digitais e codificação</h3>
      <LabField
        label="Bits a transmitir"
        value={bits}
        maxLength="24"
        onChange={(e) => setBits(e.target.value)}
        hint="Até 24 bits."
      />
      <ErrorText>{bitError}</ErrorText>
      {parsed && (
        <div className="grid-halves">
          <figure>
            <figcaption>
              NRZ-L: nível alto para 1, baixo para 0 ({transitions(nrz(parsed))}{" "}
              transições)
            </figcaption>
            <Waveform
              levels={nrz(parsed)}
              bits={parsed}
              label={`Codificação NRZ dos bits ${bits}`}
            />
          </figure>
          <figure>
            <figcaption>
              Manchester (IEEE 802.3): transição no meio de cada bit (
              {transitions(manchester(parsed))} transições)
            </figcaption>
            <Waveform
              levels={manchester(parsed)}
              bits={parsed}
              label={`Codificação Manchester dos bits ${bits}`}
            />
          </figure>
        </div>
      )}
      <h3>Sinal analógico e ruído</h3>
      <div className="form-grid">
        <LabField
          label="Amplitude (V)"
          type="number"
          min="0"
          max="5"
          step="0.1"
          value={amplitude}
          onChange={(e) => setAmplitude(e.target.value)}
        />
        <LabField
          label="Frequência (ciclos na janela)"
          type="number"
          min="1"
          max="10"
          value={frequency}
          onChange={(e) => setFrequency(e.target.value)}
        />
        <LabField
          label="Fase (graus)"
          type="number"
          min="-180"
          max="180"
          step="15"
          value={phase}
          onChange={(e) => setPhase(e.target.value)}
        />
        <LabField
          label="Ruído (desvio padrão, V)"
          type="number"
          min="0"
          max="2"
          step="0.05"
          value={noise}
          onChange={(e) => setNoise(e.target.value)}
        />
      </div>
      <AnalogPlot samples={samples} amplitude={Number(amplitude) || 0} />
      <p className="footnote">
        Linha tracejada: sinal ideal. Linha contínua: sinal com ruído. Potência
        do sinal ≈ A²/2 = {num((Number(amplitude) || 0) ** 2 / 2, 3)}; potência
        do ruído ≈ σ² = {num(noisePower, 3)}
        {noisePower > 0 &&
          ` → SNR ≈ ${num(ratioToDb((Number(amplitude) || 0) ** 2 / 2 / noisePower), 1)} dB`}
        .
      </p>
      <h3>Limites de taxa: Nyquist e Shannon</h3>
      <div className="form-grid">
        <LabField
          label="Largura de banda B (Hz)"
          type="number"
          min="1"
          value={bandwidth}
          onChange={(e) => setBandwidth(e.target.value)}
        />
        <LabField
          label="Níveis de sinal M (Nyquist)"
          type="number"
          min="2"
          max="1024"
          value={levels}
          onChange={(e) => setLevels(e.target.value)}
        />
        <LabField
          label="Relação sinal-ruído (dB, Shannon)"
          type="number"
          min="-10"
          max="80"
          value={snr}
          onChange={(e) => setSnr(e.target.value)}
        />
      </div>
      <ErrorText>{capacityError}</ErrorText>
      {capacity && (
        <Results>
          <KeyValues
            items={[
              [
                "Nyquist: 2 · B · log₂(M)",
                `2 × ${num(Number(bandwidth), 0)} Hz × log₂(${levels}) = ${formatRate(capacity.nyquist)}`,
              ],
              ["S/N linear", `10^(${snr}/10) = ${num(snrRatio, 2)}`],
              [
                "Shannon: B · log₂(1 + S/N)",
                `${num(Number(bandwidth), 0)} Hz × log₂(1 + ${num(snrRatio, 2)}) = ${formatRate(capacity.shannon)}`,
              ],
            ]}
          />
          <p>
            {capacity.nyquist > capacity.shannon
              ? `Com ${levels} níveis, Nyquist permitiria mais do que o canal comporta com esse ruído: o limite efetivo é o de Shannon (${formatRate(capacity.shannon)}). Níveis demais ficam indistinguíveis no ruído.`
              : `O limite de Nyquist com ${levels} níveis (${formatRate(capacity.nyquist)}) fica abaixo do de Shannon: mais níveis poderiam aumentar a taxa até perto de ${formatRate(capacity.shannon)}.`}
          </p>
        </Results>
      )}
      <Explanation>
        <p>
          <strong>Nyquist</strong> supõe um canal sem ruído de banda B: no
          máximo 2B símbolos por segundo; com M níveis, cada símbolo leva
          log₂(M) bits. <strong>Shannon</strong> supõe ruído branco gaussiano e
          dá o limite teórico de taxa sem erros, qualquer que seja a
          codificação. Taxas reais ficam abaixo dos dois.
        </p>
        <p>
          O NRZ tem menos transições, então sequências longas de bits iguais
          dificultam a sincronização. O Manchester garante uma transição por
          bit, facilitando recuperar o relógio, mas exige o dobro da taxa de
          sinalização; foi usado no Ethernet de 10 Mbit/s.
        </p>
      </Explanation>
    </>
  );
}

/* ---------- LAB-13 ---------- */

export function PerformanceLab() {
  const [size, setSize] = useState("1500");
  const [rate, setRate] = useState("100");
  const [distance, setDistance] = useState("2000");
  const [speed, setSpeed] = useState("2");
  const [queue, setQueue] = useState("1");
  const [proc, setProc] = useState("20");
  let result = null;
  let error = "";
  const bits = Number(size) * 8;
  try {
    result = delays({
      bits,
      rate: Number(rate) * 1e6,
      distance: Number(distance) * 1e3,
      speed: Number(speed) * 1e8,
      queue: Number(queue) / 1e3,
      processing: Number(proc) / 1e6,
    });
  } catch (e) {
    error = e.message;
  }
  const rows = result && [
    ["processing", "Processamento", "d_proc (informado)", `${proc} µs`],
    ["queue", "Fila", "d_fila (informado)", `${queue} ms`],
    [
      "transmission",
      "Transmissão",
      "L / R",
      `${num(bits, 0)} bits ÷ ${num(Number(rate))} Mbit/s`,
    ],
    [
      "propagation",
      "Propagação",
      "d / s",
      `${num(Number(distance))} km ÷ ${num(Number(speed))}×10⁸ m/s`,
    ],
  ];
  const label = {
    processing: "processamento",
    queue: "fila",
    transmission: "transmissão",
    propagation: "propagação",
  };
  return (
    <>
      <div className="form-grid">
        <LabField
          label="Tamanho do pacote L (bytes)"
          type="number"
          min="1"
          max="10000000"
          value={size}
          onChange={(e) => setSize(e.target.value)}
        />
        <LabField
          label="Taxa de transmissão R (Mbit/s)"
          type="number"
          min="0.001"
          step="any"
          value={rate}
          onChange={(e) => setRate(e.target.value)}
        />
        <LabField
          label="Distância d (km)"
          type="number"
          min="0"
          step="any"
          value={distance}
          onChange={(e) => setDistance(e.target.value)}
        />
        <LabField
          label="Velocidade de propagação s (×10⁸ m/s)"
          type="number"
          min="0.1"
          max="3"
          step="0.1"
          value={speed}
          onChange={(e) => setSpeed(e.target.value)}
          hint="Cerca de 2 em cobre e fibra; 3 no vácuo."
        />
        <LabField
          label="Atraso de fila (ms)"
          type="number"
          min="0"
          step="any"
          value={queue}
          onChange={(e) => setQueue(e.target.value)}
        />
        <LabField
          label="Atraso de processamento (µs)"
          type="number"
          min="0"
          step="any"
          value={proc}
          onChange={(e) => setProc(e.target.value)}
        />
      </div>
      <ErrorText>{error}</ErrorText>
      {result && (
        <>
          <Results>
            <div className="table-scroll">
              <table className="compact">
                <caption>Componentes do atraso em um enlace</caption>
                <thead>
                  <tr>
                    <th scope="col">Atraso</th>
                    <th scope="col">Fórmula</th>
                    <th scope="col">Valores</th>
                    <th scope="col">Resultado</th>
                    <th scope="col">Participação</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map(([key, name, formula, values]) => (
                    <tr key={key}>
                      <td>{name}</td>
                      <td className="mono">{formula}</td>
                      <td>{values}</td>
                      <td>{formatSeconds(result[key])}</td>
                      <td>
                        <span className="share-bar" aria-hidden="true">
                          <span
                            style={{
                              width: `${(result[key] / result.total) * 100}%`,
                            }}
                          />
                        </span>
                        {num((result[key] / result.total) * 100, 1)}%
                      </td>
                    </tr>
                  ))}
                  <tr>
                    <td>Total (latência em um sentido)</td>
                    <td className="mono">soma</td>
                    <td>—</td>
                    <td>
                      <strong>{formatSeconds(result.total)}</strong>
                    </td>
                    <td>100%</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <KeyValues
              items={[
                [
                  "Largura de banda do enlace (R)",
                  `${num(Number(rate))} Mbit/s`,
                ],
                ["Latência em um sentido", formatSeconds(result.total)],
                [
                  "Produto banda × atraso de propagação",
                  `${num(result.bandwidthDelay, 0)} bits em trânsito no enlace`,
                ],
                [
                  "Throughput para-e-espera",
                  `${num(result.stopAndWait / 1e6, 3)} Mbit/s`,
                ],
              ]}
            />
            <p>O termo dominante é o atraso de {label[result.dominant]}.</p>
          </Results>
          <Explanation>
            <p>
              <strong>Largura de banda</strong> é a taxa do enlace (R).{" "}
              <strong>Latência</strong> é o tempo de um bit ir de uma ponta à
              outra: aumentar R só reduz o termo de transmissão, nunca o de
              propagação. <strong>Throughput</strong> é o que se obtém de fato:
              se o remetente envia um pacote e espera resposta antes do próximo
              (para-e-espera), o throughput fica em L ÷ (L/R + 2·d_prop + …),
              bem abaixo de R quando a distância é grande. Por isso protocolos
              enviam vários pacotes por janela.
            </p>
            <p>
              O atraso de fila varia com a carga e é a principal fonte de
              jitter. O modelo considera um único enlace; em um caminho real, os
              atrasos se somam salto a salto.
            </p>
          </Explanation>
        </>
      )}
    </>
  );
}
