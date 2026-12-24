/**
 * Local subnet arithmetic for LAB-03, so the binary view updates on every
 * keystroke without a request per character. It mirrors the engine's
 * `addressing.subnet` policy (Python ipaddress.hosts): IPv4 excludes network
 * and broadcast except /31 and /32; IPv6 excludes the subnet-router anycast
 * (network address) except /127 and /128. The lab's "Conferir com o motor"
 * button sends the same input to /addressing/subnet for comparison.
 */

function parseIPv4(text) {
  const parts = text.split(".");
  if (parts.length !== 4) return null;
  let value = 0n;
  for (const part of parts) {
    if (!/^(0|[1-9]\d{0,2})$/.test(part) || Number(part) > 255) return null;
    value = (value << 8n) | BigInt(part);
  }
  return value;
}

function parseIPv6(text) {
  if (!/^[0-9a-fA-F:]+$/.test(text) || text.includes(":::")) return null;
  const halves = text.split("::");
  if (halves.length > 2) return null;
  const groups = (h) => (h ? h.split(":") : []);
  const head = groups(halves[0]);
  const tail = halves.length === 2 ? groups(halves[1]) : [];
  const missing = 8 - head.length - tail.length;
  if (halves.length === 1 ? head.length !== 8 : missing < 1) return null;
  const all = [
    ...head,
    ...Array(halves.length === 2 ? missing : 0).fill("0"),
    ...tail,
  ];
  let value = 0n;
  for (const group of all) {
    if (!/^[0-9a-fA-F]{1,4}$/.test(group)) return null;
    value = (value << 16n) | BigInt(`0x${group}`);
  }
  return value;
}

export function formatIPv4(value) {
  return [24n, 16n, 8n, 0n].map((s) => String((value >> s) & 255n)).join(".");
}

/** RFC 5952 text form: lowercase, longest zero run (≥ 2 groups) as "::". */
export function formatIPv6(value) {
  const groups = [];
  for (let s = 112n; s >= 0n; s -= 16n)
    groups.push(Number((value >> s) & 0xffffn));
  let best = [-1, 0];
  for (let i = 0; i < 8;) {
    if (groups[i] !== 0) {
      i += 1;
      continue;
    }
    let j = i;
    while (j < 8 && groups[j] === 0) j += 1;
    if (j - i > best[1]) best = [i, j - i];
    i = j;
  }
  const hex = groups.map((g) => g.toString(16));
  if (best[1] < 2) return hex.join(":");
  const left = hex.slice(0, best[0]).join(":");
  const right = hex.slice(best[0] + best[1]).join(":");
  return `${left}::${right}`;
}

function maskToPrefix(mask) {
  const value = parseIPv4(mask);
  if (value === null) return null;
  const bits = value.toString(2).padStart(32, "0");
  if (!/^1*0*$/.test(bits)) return null;
  return bits.indexOf("0") === -1 ? 32 : bits.indexOf("0");
}

/**
 * Accepts "address/prefix", or an address plus a separate prefix or IPv4
 * mask. Throws Error with a Portuguese message on invalid input.
 */
export function calculate(address, prefixOrMask) {
  const raw = String(address).trim();
  let [host, inlinePrefix] = raw.split("/");
  const spec =
    inlinePrefix ??
    String(prefixOrMask ?? "")
      .trim()
      .replace(/^\//, "");
  const version = host.includes(":") ? 6 : 4;
  const value = version === 4 ? parseIPv4(host) : parseIPv6(host);
  if (value === null)
    throw new Error(
      version === 4
        ? "Endereço IPv4 inválido: use quatro octetos de 0 a 255."
        : "Endereço IPv6 inválido.",
    );
  const width = version === 4 ? 32 : 128;
  let prefix;
  if (/^\d{1,3}$/.test(spec)) prefix = Number(spec);
  else if (version === 4 && spec.includes(".")) {
    prefix = maskToPrefix(spec);
    if (prefix === null)
      throw new Error(
        "Máscara inválida: deve ter bits 1 contíguos seguidos de bits 0.",
      );
  } else
    throw new Error(
      "Informe um prefixo (por exemplo, 24) ou uma máscara IPv4.",
    );
  if (prefix < 0 || prefix > width)
    throw new Error(
      `Prefixo fora do intervalo para IPv${version}: 0 a ${width}.`,
    );
  const hostBits = BigInt(width - prefix);
  const all = (1n << BigInt(width)) - 1n;
  const mask = (all >> hostBits) << hostBits;
  const network = value & mask;
  const last = network | (~mask & all);
  const total = 1n << hostBits;
  let first = network;
  let lastHost = last;
  if (prefix < width - 1) {
    first = network + 1n;
    if (version === 4) lastHost = last - 1n;
  }
  const format = version === 4 ? formatIPv4 : formatIPv6;
  const binary = value.toString(2).padStart(width, "0");
  return {
    version,
    prefix,
    hostBits: width - prefix,
    address: format(value),
    cidr: `${format(network)}/${prefix}`,
    netmask: version === 4 ? formatIPv4(mask) : formatIPv6(mask),
    network: format(network),
    broadcast: version === 4 && prefix < 31 ? format(last) : null,
    firstAddress: format(network),
    lastAddress: format(last),
    firstHost: format(first),
    lastHost: format(lastHost),
    total: total.toString(),
    hosts: (lastHost - first + 1n).toString(),
    binary,
    networkBits: binary.slice(0, prefix),
    hostBitsValue: binary.slice(prefix),
  };
}

/** Groups a bit string for display: octets for IPv4, 16-bit groups for IPv6. */
export function groupBits(bits, version) {
  const size = version === 4 ? 8 : 16;
  const out = [];
  for (let i = 0; i < bits.length; i += size) out.push(bits.slice(i, i + size));
  return out;
}
