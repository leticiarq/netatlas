/**
 * Transport-layer models for LAB-06 (handshake and close) and LAB-07 (TCP
 * versus UDP). LAB-07 is a deliberately simple stop-and-wait model: one
 * segment at a time, fixed timeout, independent loss per message. Real TCP
 * pipelines many segments and adapts its timer; the lab says so.
 */
import { random } from "./physical.js";

/* ---------- LAB-06 ---------- */

export function handshake(clientIsn, serverIsn, bytes = 100) {
  for (const v of [clientIsn, serverIsn])
    if (!Number.isInteger(v) || v < 0 || v > 4294967295)
      throw new Error("Números de sequência vão de 0 a 4294967295 (32 bits).");
  const wrap = (n) => n % 4294967296;
  const c = clientIsn;
  const s = serverIsn;
  return [
    {
      from: "client",
      flags: ["SYN"],
      seq: c,
      ack: null,
      client: "SYN-SENT",
      server: "LISTEN",
      phase: "Abertura",
      text: "O cliente escolhe o ISN e envia SYN. O SYN consome um número de sequência.",
    },
    {
      from: "server",
      flags: ["SYN", "ACK"],
      seq: s,
      ack: wrap(c + 1),
      client: "SYN-SENT",
      server: "SYN-RECEIVED",
      phase: "Abertura",
      text: `O servidor envia seu ISN e confirma o SYN do cliente: ack = ${c} + 1.`,
    },
    {
      from: "client",
      flags: ["ACK"],
      seq: wrap(c + 1),
      ack: wrap(s + 1),
      client: "ESTABLISHED",
      server: "ESTABLISHED",
      phase: "Abertura",
      text: `O cliente confirma o SYN do servidor: ack = ${s} + 1. A conexão está estabelecida.`,
    },
    {
      from: "client",
      flags: ["ACK", "PSH"],
      seq: wrap(c + 1),
      ack: wrap(s + 1),
      len: bytes,
      client: "ESTABLISHED",
      server: "ESTABLISHED",
      phase: "Dados",
      text: `O cliente envia ${bytes} bytes; eles ocupam os números ${wrap(c + 1)} a ${wrap(c + bytes)}.`,
    },
    {
      from: "server",
      flags: ["ACK"],
      seq: wrap(s + 1),
      ack: wrap(c + 1 + bytes),
      client: "ESTABLISHED",
      server: "ESTABLISHED",
      phase: "Dados",
      text: `O servidor confirma: espera agora o byte ${wrap(c + 1 + bytes)}.`,
    },
    {
      from: "client",
      flags: ["FIN", "ACK"],
      seq: wrap(c + 1 + bytes),
      ack: wrap(s + 1),
      client: "FIN-WAIT-1",
      server: "ESTABLISHED",
      phase: "Encerramento",
      text: "O cliente não tem mais dados e envia FIN. O FIN também consome um número.",
    },
    {
      from: "server",
      flags: ["ACK"],
      seq: wrap(s + 1),
      ack: wrap(c + 2 + bytes),
      client: "FIN-WAIT-2",
      server: "CLOSE-WAIT",
      phase: "Encerramento",
      text: "O servidor confirma o FIN. O sentido cliente→servidor está fechado; o servidor ainda pode enviar.",
    },
    {
      from: "server",
      flags: ["FIN", "ACK"],
      seq: wrap(s + 1),
      ack: wrap(c + 2 + bytes),
      client: "FIN-WAIT-2",
      server: "LAST-ACK",
      phase: "Encerramento",
      text: "O servidor também termina e envia o próprio FIN.",
    },
    {
      from: "client",
      flags: ["ACK"],
      seq: wrap(c + 2 + bytes),
      ack: wrap(s + 2),
      client: "TIME-WAIT",
      server: "CLOSED",
      phase: "Encerramento",
      text: "O cliente confirma o FIN e fica em TIME-WAIT (2 × MSL) antes de CLOSED, para absorver segmentos atrasados.",
    },
  ];
}

/* ---------- LAB-07 ---------- */

/**
 * Simulates `count` segments with loss probability `loss` (0–0.9) and a
 * one-way delay in ms. Returns per-segment events and totals.
 */
export function transfer({
  protocol,
  count,
  loss,
  delay,
  seed = 1,
  maxAttempts = 8,
}) {
  if (!Number.isInteger(count) || count < 1 || count > 40)
    throw new Error("Use de 1 a 40 segmentos.");
  if (!(loss >= 0 && loss <= 0.9))
    throw new Error("A perda deve estar entre 0% e 90%.");
  if (!(delay >= 0 && delay <= 2000))
    throw new Error("O atraso deve estar entre 0 e 2000 ms.");
  const next = random(seed);
  const rto = 4 * delay || 1;
  const segments = [];
  const totals = {
    sent: 0,
    received: 0,
    lost: 0,
    acks: 0,
    acksLost: 0,
    retransmissions: 0,
    duplicates: 0,
    time: 0,
  };
  if (protocol === "udp") {
    for (let i = 1; i <= count; i += 1) {
      const lost = next() < loss;
      totals.sent += 1;
      if (lost) totals.lost += 1;
      else totals.received += 1;
      segments.push({
        n: i,
        attempts: [{ data: lost ? "lost" : "ok" }],
        delivered: !lost,
      });
    }
    totals.time = delay;
    return {
      segments,
      totals,
      delivered: segments.filter((s) => s.delivered).map((s) => s.n),
      inOrder: true,
      complete: totals.received === count,
    };
  }
  for (let i = 1; i <= count; i += 1) {
    const attempts = [];
    let received = false;
    let done = false;
    while (!done && attempts.length < maxAttempts) {
      totals.sent += 1;
      if (attempts.length) totals.retransmissions += 1;
      if (next() < loss) {
        totals.lost += 1;
        attempts.push({ data: "lost" });
        totals.time += rto;
        continue;
      }
      if (received) totals.duplicates += 1;
      else totals.received += 1;
      received = true;
      totals.acks += 1;
      if (next() < loss) {
        totals.acksLost += 1;
        attempts.push({ data: "ok", ack: "lost" });
        totals.time += rto;
        continue;
      }
      attempts.push({ data: "ok", ack: "ok" });
      totals.time += 2 * delay;
      done = true;
    }
    segments.push({ n: i, attempts, delivered: received, confirmed: done });
    // Too many failures: the sender gives up (real TCP would abort the connection).
    if (!done) break;
  }
  const delivered = segments.filter((s) => s.delivered).map((s) => s.n);
  return {
    segments,
    totals,
    delivered,
    inOrder: true,
    complete: delivered.length === count,
    gaveUp: segments.some((s) => !s.confirmed),
  };
}
