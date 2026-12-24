/**
 * Small, deterministic models for the network- and link-layer labs: ARP,
 * TTL, Dijkstra, NAT/PAT, VLAN and firewall rule evaluation. They operate on
 * plain objects only and never touch the operating system.
 */
import { calculate } from "./subnet.js";

/* ---------- LAB-04: ARP ---------- */

export const arpHosts = [
  { id: "pc1", name: "PC-1", ip: "192.0.2.10", mac: "00:00:5e:00:53:0a" },
  { id: "pc2", name: "PC-2", ip: "192.0.2.20", mac: "00:00:5e:00:53:14" },
  {
    id: "printer",
    name: "Impressora",
    ip: "192.0.2.30",
    mac: "00:00:5e:00:53:1e",
  },
  {
    id: "gw",
    name: "Roteador (gateway)",
    ip: "192.0.2.1",
    mac: "00:00:5e:00:53:01",
  },
];
export const arpRemote = {
  id: "web",
  name: "Servidor na Internet",
  ip: "198.51.100.20",
};

const sameSubnet = (a, b, prefix = 24) =>
  calculate(a, prefix).network === calculate(b, prefix).network;

/** Steps for sending one IP packet from `from` to the destination IP. */
export function arpSteps(fromId, toIp, table = {}) {
  const from = arpHosts.find((h) => h.id === fromId);
  const local = sameSubnet(from.ip, toIp);
  const gateway = arpHosts.find((h) => h.id === "gw");
  const nextHop = local ? arpHosts.find((h) => h.ip === toIp) : gateway;
  const steps = [
    {
      kind: "decide",
      text: local
        ? `${toIp} está na mesma sub-rede (192.0.2.0/24): ${from.name} entrega diretamente e precisa do MAC do próprio destino.`
        : `${toIp} está fora da sub-rede 192.0.2.0/24: ${from.name} envia ao gateway padrão ${gateway.ip} e precisa do MAC do roteador, não do servidor remoto.`,
    },
  ];
  const known = table[nextHop.ip];
  const newTable = { ...table };
  if (known) {
    steps.push({
      kind: "cache",
      text: `A tabela ARP já tem ${nextHop.ip} → ${known}. Nenhuma consulta é necessária.`,
    });
  } else {
    steps.push(
      {
        kind: "request",
        from: from.id,
        to: "all",
        text: `ARP Request em broadcast (destino ff:ff:ff:ff:ff:ff): "Quem tem ${nextHop.ip}? Responda para ${from.ip}". O switch repassa a todas as portas.`,
      },
      {
        kind: "ignore",
        text: `Os outros hosts recebem o broadcast, veem que ${nextHop.ip} não é deles e descartam.`,
      },
      {
        kind: "reply",
        from: nextHop.id,
        to: from.id,
        text: `${nextHop.name} responde em unicast: "${nextHop.ip} está em ${nextHop.mac}".`,
      },
      {
        kind: "table",
        text: `${from.name} grava ${nextHop.ip} → ${nextHop.mac} na tabela ARP (a entrada expira depois de um tempo).`,
      },
    );
    newTable[nextHop.ip] = nextHop.mac;
  }
  steps.push({
    kind: "frame",
    from: from.id,
    to: nextHop.id,
    text: `Quadro enviado: MAC de destino ${nextHop.mac}, IP de destino ${toIp}${
      local
        ? "."
        : ". O IP de destino continua sendo o do servidor remoto; só o MAC aponta para o gateway."
    }`,
  });
  return { steps, table: newTable, nextHop, local };
}

/* ---------- LAB-09: TTL ---------- */

/** Walks a packet across `routers` hops with an initial TTL. */
export function ttlWalk(initialTtl, routers) {
  if (!Number.isInteger(initialTtl) || initialTtl < 1 || initialTtl > 255)
    throw new Error("O TTL deve ser um inteiro entre 1 e 255.");
  const hops = [];
  let ttl = initialTtl;
  for (let i = 1; i <= routers; i += 1) {
    const before = ttl;
    ttl -= 1;
    if (ttl === 0) {
      hops.push({ router: i, before, after: 0, expired: true });
      return {
        hops,
        delivered: false,
        message: `O roteador R${i} decrementou o TTL de 1 para 0, descartou o pacote e enviou à origem um ICMP Time Exceeded (tipo 11, código 0).`,
      };
    }
    hops.push({ router: i, before, after: ttl, expired: false });
  }
  return {
    hops,
    delivered: true,
    message: `O pacote atravessou ${routers} roteador(es) e chegou ao destino com TTL ${ttl}.`,
  };
}

/* ---------- LAB-10: Dijkstra ---------- */

export const routingNodes = ["A", "B", "C", "D", "E", "F"];
export const routingLinks = [
  { id: "A-B", a: "A", b: "B", cost: 2 },
  { id: "A-C", a: "A", b: "C", cost: 5 },
  { id: "B-C", a: "B", b: "C", cost: 1 },
  { id: "B-D", a: "B", b: "D", cost: 5 },
  { id: "C-E", a: "C", b: "E", cost: 2 },
  { id: "D-E", a: "D", b: "E", cost: 1 },
  { id: "D-F", a: "D", b: "F", cost: 2 },
  { id: "E-F", a: "E", b: "F", cost: 6 },
];

/**
 * Dijkstra over undirected links with non-negative costs. Ties are broken
 * by node name so the result and the trace are deterministic.
 */
export function dijkstra(nodes, links, source) {
  const dist = Object.fromEntries(nodes.map((n) => [n, Infinity]));
  const prev = Object.fromEntries(nodes.map((n) => [n, null]));
  dist[source] = 0;
  const visited = new Set();
  const order = [];
  const active = links.filter((l) => !l.down);
  while (visited.size < nodes.length) {
    const candidates = nodes.filter(
      (n) => !visited.has(n) && dist[n] < Infinity,
    );
    if (!candidates.length) break;
    candidates.sort((x, y) => dist[x] - dist[y] || x.localeCompare(y));
    const u = candidates[0];
    visited.add(u);
    const updates = [];
    for (const l of active) {
      if (l.a !== u && l.b !== u) continue;
      const v = l.a === u ? l.b : l.a;
      if (visited.has(v)) continue;
      if (dist[u] + l.cost < dist[v]) {
        dist[v] = dist[u] + l.cost;
        prev[v] = u;
        updates.push(`${v}: ${dist[v]} via ${u}`);
      }
    }
    order.push({ node: u, distance: dist[u], updates });
  }
  return { dist, prev, order };
}

export function pathTo(prev, target) {
  const path = [];
  for (let n = target; n; n = prev[n]) path.unshift(n);
  return path;
}

/* ---------- LAB-14: NAT/PAT ---------- */

export const natPublicIp = "203.0.113.5";

export function natOutbound(
  table,
  { insideIp, insidePort, remoteIp, remotePort, protocol },
) {
  const existing = table.find(
    (e) =>
      e.insideIp === insideIp &&
      e.insidePort === insidePort &&
      e.protocol === protocol &&
      e.remoteIp === remoteIp &&
      e.remotePort === remotePort,
  );
  if (existing) return { table, entry: existing, created: false };
  const used = new Set(table.map((e) => e.publicPort));
  let publicPort = 40000;
  while (used.has(publicPort)) publicPort += 1;
  const entry = {
    protocol,
    insideIp,
    insidePort,
    publicIp: natPublicIp,
    publicPort,
    remoteIp,
    remotePort,
  };
  return { table: [...table, entry], entry, created: true };
}

/** Return traffic: only packets matching an existing entry are translated back. */
export function natInbound(
  table,
  { publicPort, remoteIp, remotePort, protocol },
) {
  return (
    table.find(
      (e) =>
        e.publicPort === publicPort &&
        e.protocol === protocol &&
        e.remoteIp === remoteIp &&
        e.remotePort === remotePort,
    ) || null
  );
}

/* ---------- LAB-15: VLAN ---------- */

export const vlanDevices = [
  { id: "a", name: "PC-A", ip: "10.0.10.11" },
  { id: "b", name: "PC-B", ip: "10.0.10.12" },
  { id: "c", name: "PC-C", ip: "10.0.20.21" },
  { id: "d", name: "PC-D", ip: "10.0.20.22" },
  { id: "e", name: "Servidor", ip: "10.0.30.31" },
];
export const vlanSubnets = {
  10: "10.0.10.0/24",
  20: "10.0.20.0/24",
  30: "10.0.30.0/24",
};

export function vlanPath(assignments, from, to, routing) {
  const vf = assignments[from];
  const vt = assignments[to];
  if (from === to)
    return { ok: false, steps: ["Origem e destino são o mesmo dispositivo."] };
  if (vf === vt)
    return {
      ok: true,
      steps: [
        `Os dois estão na VLAN ${vf}: mesmo domínio de broadcast.`,
        "O ARP é resolvido dentro da VLAN e o switch encaminha o quadro diretamente, sem roteador.",
      ],
    };
  if (!routing)
    return {
      ok: false,
      steps: [
        `Origem na VLAN ${vf} e destino na VLAN ${vt}: domínios de broadcast diferentes.`,
        "O switch não encaminha quadros entre VLANs, e sem roteamento entre VLANs o pacote não chega.",
      ],
    };
  return {
    ok: true,
    steps: [
      `Origem na VLAN ${vf} e destino na VLAN ${vt}: é preciso rotear.`,
      `A origem envia o quadro ao seu gateway (interface da VLAN ${vf}), pelo trunk 802.1Q com a tag ${vf}.`,
      `O roteador encaminha o pacote para a sub-rede da VLAN ${vt} e devolve o quadro pelo trunk com a tag ${vt}.`,
      "O switch entrega o quadro ao destino na porta access da VLAN de destino.",
    ],
  };
}

/* ---------- LAB-16: firewall ---------- */

function matchAddress(rule, ip) {
  if (!rule || rule === "any") return true;
  try {
    const [net, prefix] = rule.split("/");
    return (
      calculate(ip, prefix ?? 32).network ===
      calculate(net, prefix ?? 32).network
    );
  } catch {
    return false;
  }
}

function matchPort(rule, protocol, port) {
  if (!rule || rule === "any") return true;
  if (protocol === "icmp") return false; // ICMP has no ports.
  const [low, high = low] = String(rule).split("-").map(Number);
  return port >= low && port <= high;
}

export function validateRule(rule) {
  const errors = [];
  for (const key of ["src", "dst"]) {
    const value = rule[key];
    if (value && value !== "any") {
      try {
        const [net, prefix] = value.split("/");
        if (net.includes(":")) throw new Error();
        calculate(net, prefix ?? 32);
      } catch {
        errors.push(
          `${key === "src" ? "Origem" : "Destino"} deve ser "any", um IPv4 ou um IPv4/prefixo.`,
        );
      }
    }
  }
  if (rule.port && rule.port !== "any") {
    const m = /^(\d{1,5})(?:-(\d{1,5}))?$/.exec(rule.port);
    if (
      !m ||
      Number(m[1]) < 1 ||
      Number(m[2] ?? m[1]) > 65535 ||
      Number(m[2] ?? m[1]) < Number(m[1])
    )
      errors.push(
        'Porta deve ser "any", um número de 1 a 65535 ou um intervalo como 1000-2000.',
      );
    if (rule.protocol === "icmp")
      errors.push("ICMP não usa portas; deixe a porta como any.");
  }
  return errors;
}

/** First matching rule decides; otherwise the default policy applies. */
export function evaluate(rules, packet, defaultPolicy) {
  const trace = [];
  for (let i = 0; i < rules.length; i += 1) {
    const r = rules[i];
    const checks = [
      r.protocol === "any" || r.protocol === packet.protocol,
      matchAddress(r.src, packet.src),
      matchAddress(r.dst, packet.dst),
      matchPort(r.port, packet.protocol, packet.port),
    ];
    const matched = checks.every(Boolean);
    trace.push({ index: i, matched });
    if (matched) return { decision: r.action, rule: i, trace };
  }
  return { decision: defaultPolicy, rule: null, trace };
}
