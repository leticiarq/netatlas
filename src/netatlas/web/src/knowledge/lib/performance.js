/**
 * Nodal delay model (Kurose & Ross): d = d_proc + d_queue + d_trans + d_prop,
 * with d_trans = L / R and d_prop = distance / speed. All inputs in SI-based
 * units the lab converts from the form: bits, bit/s, metres, m/s, seconds.
 */
export function delays({
  bits,
  rate,
  distance,
  speed,
  queue = 0,
  processing = 0,
}) {
  for (const [name, value] of Object.entries({
    bits,
    rate,
    distance,
    speed,
    queue,
    processing,
  }))
    if (!Number.isFinite(value) || value < 0)
      throw new Error(`Valor inválido: ${name}.`);
  if (rate <= 0)
    throw new Error("A taxa de transmissão deve ser maior que zero.");
  if (speed <= 0)
    throw new Error("A velocidade de propagação deve ser maior que zero.");
  const transmission = bits / rate;
  const propagation = distance / speed;
  const total = processing + queue + transmission + propagation;
  const terms = { processing, queue, transmission, propagation };
  const dominant = Object.entries(terms).sort((a, b) => b[1] - a[1])[0][0];
  return {
    ...terms,
    total,
    dominant,
    /** Bits "in flight" on the link: bandwidth-delay product R · d_prop. */
    bandwidthDelay: rate * propagation,
    /** One packet, then wait for a tiny reply: stop-and-wait throughput. */
    stopAndWait:
      bits / (transmission + 2 * propagation + 2 * processing + queue),
  };
}

export function formatSeconds(seconds) {
  const abs = Math.abs(seconds);
  const [value, unit] =
    abs >= 1
      ? [seconds, "s"]
      : abs >= 1e-3
        ? [seconds * 1e3, "ms"]
        : abs >= 1e-6
          ? [seconds * 1e6, "µs"]
          : [seconds * 1e9, "ns"];
  return `${value.toLocaleString("pt-BR", { maximumFractionDigits: 3 })} ${unit}`;
}
