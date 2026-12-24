/**
 * Physical-layer models for LAB-17. Encodings follow the IEEE 802.3
 * convention for Manchester (0 = high-to-low, 1 = low-to-high in the middle
 * of the bit); some textbooks use the opposite (G. E. Thomas) convention.
 */

/** Deterministic pseudo-random generator (mulberry32) for reproducible noise. */
export function random(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function parseBits(text, max = 24) {
  const bits = String(text).replace(/\s+/g, "");
  if (!/^[01]+$/.test(bits)) throw new Error("Use apenas 0 e 1.");
  if (bits.length > max) throw new Error(`Use no máximo ${max} bits.`);
  return [...bits].map(Number);
}

/** NRZ-L: level +1 for 1 and −1 for 0, constant during the whole bit. */
export function nrz(bits) {
  return bits.flatMap((b) => [b ? 1 : -1, b ? 1 : -1]);
}

/** Manchester (IEEE 802.3): two half-bit levels per bit, always a transition in the middle. */
export function manchester(bits) {
  return bits.flatMap((b) => (b ? [-1, 1] : [1, -1]));
}

/** Transitions in a half-bit level sequence (useful for clock recovery). */
export function transitions(levels) {
  let count = 0;
  for (let i = 1; i < levels.length; i += 1)
    if (levels[i] !== levels[i - 1]) count += 1;
  return count;
}

/**
 * Samples of A·sin(2πft + φ) over `duration` seconds, plus Gaussian-like
 * noise of standard deviation `noise` (Box–Muller with a seeded generator).
 */
export function analog({
  amplitude,
  frequency,
  phaseDeg = 0,
  noise = 0,
  duration = 1,
  samples = 240,
  seed = 7,
}) {
  const next = random(seed);
  const phase = (phaseDeg * Math.PI) / 180;
  const out = [];
  for (let i = 0; i < samples; i += 1) {
    const t = (i / (samples - 1)) * duration;
    let n = 0;
    if (noise > 0) {
      const u = Math.max(next(), 1e-12);
      n = noise * Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * next());
    }
    out.push({
      t,
      clean: amplitude * Math.sin(2 * Math.PI * frequency * t + phase),
      value: amplitude * Math.sin(2 * Math.PI * frequency * t + phase) + n,
    });
  }
  return out;
}

/** Nyquist: maximum bit rate of a noiseless channel, C = 2·B·log2(M). */
export function nyquist(bandwidthHz, levels) {
  if (!(bandwidthHz > 0))
    throw new Error("A largura de banda deve ser positiva.");
  if (!Number.isInteger(levels) || levels < 2)
    throw new Error("Use ao menos 2 níveis de sinal.");
  return 2 * bandwidthHz * Math.log2(levels);
}

export const dbToRatio = (db) => 10 ** (db / 10);
export const ratioToDb = (ratio) => 10 * Math.log10(ratio);

/** Shannon: capacity of a channel with white Gaussian noise, C = B·log2(1 + S/N). */
export function shannon(bandwidthHz, snrDb) {
  if (!(bandwidthHz > 0))
    throw new Error("A largura de banda deve ser positiva.");
  if (!Number.isFinite(snrDb))
    throw new Error("Informe a relação sinal-ruído em dB.");
  return bandwidthHz * Math.log2(1 + dbToRatio(snrDb));
}

export function formatRate(bps) {
  const units = [
    [1e9, "Gbit/s"],
    [1e6, "Mbit/s"],
    [1e3, "kbit/s"],
  ];
  for (const [base, unit] of units)
    if (Math.abs(bps) >= base)
      return `${(bps / base).toLocaleString("pt-BR", { maximumFractionDigits: 2 })} ${unit}`;
  return `${bps.toLocaleString("pt-BR", { maximumFractionDigits: 2 })} bit/s`;
}
