// Unit tests for the deterministic models behind the simulated labs. They
// check the arithmetic and protocol rules the labs teach, not the UI.
import { test } from "node:test";
import assert from "node:assert/strict";

const lib = "../../src/netatlas/web/src/knowledge/lib/";
const { calculate, groupBits } = await import(`${lib}subnet.js`);
const physical = await import(`${lib}physical.js`);
const { delays, formatSeconds } = await import(`${lib}performance.js`);
const net = await import(`${lib}network-sims.js`);
const { handshake, transfer } = await import(`${lib}transport-sims.js`);
const app = await import(`${lib}application-sims.js`);
const { encapsulate, utf8Length, MAX_MESSAGE_BYTES } = await import(
  `${lib}encapsulation.js`
);
const { layoutFields, offsets } = await import(`${lib}layout.js`);
const { headers } =
  await import("../../src/netatlas/web/src/knowledge/content/headers.js");

test("subnet calculator follows IPv4 and IPv6 addressing rules", () => {
  const s = calculate("192.0.2.77/26");
  assert.equal(s.network, "192.0.2.64");
  assert.equal(s.broadcast, "192.0.2.127");
  assert.equal(s.firstHost, "192.0.2.65");
  assert.equal(s.lastHost, "192.0.2.126");
  assert.equal(s.hosts, "62");
  assert.equal(s.netmask, "255.255.255.192");
  assert.deepEqual(calculate("192.0.2.77", "255.255.255.192"), s);
  // RFC 3021 point-to-point /31: two usable addresses, no broadcast.
  const p2p = calculate("198.51.100.4/31");
  assert.equal(p2p.hosts, "2");
  assert.equal(p2p.broadcast, null);
  assert.equal(calculate("203.0.113.9/32").hosts, "1");
  assert.throws(() => calculate("192.0.2.1", "255.0.255.0"), /contíguos/);
  assert.throws(() => calculate("192.0.2.300/24"), /IPv4 inválido/);
  assert.throws(() => calculate("192.0.2.1/33"), /0 a 32/);
  const v6 = calculate("2001:db8:0:1::5/64");
  assert.equal(v6.cidr, "2001:db8:0:1::/64");
  assert.equal(v6.broadcast, null);
  assert.equal(v6.total, (2n ** 64n).toString());
  assert.deepEqual(groupBits("1".repeat(16), 4), ["11111111", "11111111"]);
});

test("physical layer encodings and channel capacity", () => {
  const bits = physical.parseBits("1111 0000");
  assert.equal(physical.transitions(physical.nrz([1, 1, 1, 1])), 0);
  const m = physical.manchester(bits);
  // Manchester always changes level in the middle of each bit.
  for (let i = 0; i < m.length; i += 2) assert.notEqual(m[i], m[i + 1]);
  assert.deepEqual(physical.manchester([0, 1]), [1, -1, -1, 1]);
  assert.throws(() => physical.parseBits("102"), /0 e 1/);
  assert.equal(physical.nyquist(3000, 2), 6000);
  assert.equal(physical.nyquist(3000, 4), 12000);
  assert.equal(physical.dbToRatio(30), 1000);
  assert.ok(Math.abs(physical.shannon(3000, 30) - 29901.67) < 0.01);
  assert.throws(() => physical.nyquist(0, 2), /positiva/);
  // Same seed, same noise: labs are reproducible.
  const a = physical.analog({ amplitude: 1, frequency: 2, noise: 0.2 });
  const b = physical.analog({ amplitude: 1, frequency: 2, noise: 0.2 });
  assert.deepEqual(a, b);
});

test("nodal delay model separates transmission and propagation", () => {
  const d = delays({ bits: 12000, rate: 10e6, distance: 2e6, speed: 2e8 });
  assert.ok(Math.abs(d.transmission - 0.0012) < 1e-12);
  assert.ok(Math.abs(d.propagation - 0.01) < 1e-12);
  assert.equal(d.dominant, "propagation");
  assert.ok(Math.abs(d.bandwidthDelay - 100000) < 1e-6);
  assert.throws(() => delays({ bits: 1, rate: 0, distance: 1, speed: 1 }));
  assert.equal(formatSeconds(0.0012), "1,2 ms");
});

test("ARP resolves the next hop, not the remote destination", () => {
  const remote = net.arpSteps("pc1", net.arpRemote.ip);
  assert.equal(remote.local, false);
  assert.equal(remote.nextHop.id, "gw");
  assert.ok(remote.steps.some((s) => s.kind === "request"));
  const again = net.arpSteps("pc1", net.arpRemote.ip, remote.table);
  assert.ok(again.steps.some((s) => s.kind === "cache"));
  assert.ok(!again.steps.some((s) => s.kind === "request"));
  const local = net.arpSteps("pc1", "192.0.2.30");
  assert.equal(local.local, true);
  assert.equal(local.nextHop.id, "printer");
});

test("TTL expires at the router that decrements it to zero", () => {
  const lost = net.ttlWalk(3, 5);
  assert.equal(lost.delivered, false);
  assert.equal(lost.hops.at(-1).router, 3);
  assert.match(lost.message, /Time Exceeded/);
  const ok = net.ttlWalk(64, 3);
  assert.equal(ok.delivered, true);
  assert.equal(ok.hops.at(-1).after, 61);
  assert.throws(() => net.ttlWalk(0, 1));
});

test("Dijkstra finds the cheapest paths and reacts to a failed link", () => {
  const { dist, prev } = net.dijkstra(net.routingNodes, net.routingLinks, "A");
  assert.deepEqual(dist, { A: 0, B: 2, C: 3, D: 6, E: 5, F: 8 });
  assert.deepEqual(net.pathTo(prev, "F"), ["A", "B", "C", "E", "D", "F"]);
  const down = net.routingLinks.map((l) =>
    l.id === "C-E" ? { ...l, down: true } : l,
  );
  const after = net.dijkstra(net.routingNodes, down, "A");
  assert.equal(after.dist.E, 8);
  assert.deepEqual(net.pathTo(after.prev, "F"), ["A", "B", "D", "F"]);
});

test("PAT reuses an existing mapping and only translates known return traffic", () => {
  const flow = {
    insideIp: "192.168.0.10",
    insidePort: 51000,
    remoteIp: "198.51.100.20",
    remotePort: 443,
    protocol: "tcp",
  };
  const first = net.natOutbound([], flow);
  assert.equal(first.entry.publicPort, 40000);
  assert.equal(net.natOutbound(first.table, flow).created, false);
  const second = net.natOutbound(first.table, { ...flow, insidePort: 51001 });
  assert.equal(second.entry.publicPort, 40001);
  const back = {
    publicPort: 40000,
    remoteIp: "198.51.100.20",
    remotePort: 443,
    protocol: "tcp",
  };
  assert.equal(net.natInbound(second.table, back).insideIp, "192.168.0.10");
  assert.equal(
    net.natInbound(second.table, { ...back, remoteIp: "203.0.113.9" }),
    null,
  );
});

test("VLANs need routing to talk to each other", () => {
  const assignments = { a: 10, b: 10, c: 20 };
  assert.equal(net.vlanPath(assignments, "a", "b", false).ok, true);
  assert.equal(net.vlanPath(assignments, "a", "c", false).ok, false);
  assert.equal(net.vlanPath(assignments, "a", "c", true).ok, true);
});

test("firewall rules: first match wins, ICMP has no ports", () => {
  const rules = [
    {
      action: "allow",
      protocol: "tcp",
      src: "any",
      dst: "192.0.2.10",
      port: "443",
    },
    {
      action: "deny",
      protocol: "any",
      src: "198.51.100.0/24",
      dst: "any",
      port: "any",
    },
    { action: "allow", protocol: "icmp", src: "any", dst: "any", port: "any" },
  ];
  const https = {
    protocol: "tcp",
    src: "198.51.100.7",
    dst: "192.0.2.10",
    port: 443,
  };
  assert.deepEqual(net.evaluate(rules, https, "deny").rule, 0);
  const ssh = { ...https, port: 22 };
  assert.equal(net.evaluate(rules, ssh, "allow").decision, "deny");
  const ping = { protocol: "icmp", src: "203.0.113.1", dst: "192.0.2.10" };
  assert.equal(net.evaluate(rules, ping, "deny").rule, 2);
  const other = {
    protocol: "udp",
    src: "203.0.113.1",
    dst: "192.0.2.10",
    port: 53,
  };
  assert.deepEqual(net.evaluate(rules, other, "deny"), {
    decision: "deny",
    rule: null,
    trace: [0, 1, 2].map((index) => ({ index, matched: false })),
  });
  assert.equal(net.validateRule({ protocol: "icmp", port: "80" }).length, 1);
  assert.equal(
    net.validateRule({ protocol: "tcp", port: "2000-1000" }).length,
    1,
  );
  assert.equal(
    net.validateRule({ protocol: "tcp", src: "2001:db8::1" }).length,
    1,
  );
  assert.deepEqual(
    net.validateRule({ protocol: "tcp", src: "any", port: "1000-2000" }),
    [],
  );
});

test("TCP handshake numbers follow SYN and FIN consuming one sequence number", () => {
  const steps = handshake(1000, 5000, 100);
  assert.deepEqual(steps[0].flags, ["SYN"]);
  assert.equal(steps[1].ack, 1001);
  assert.equal(steps[2].ack, 5001);
  assert.equal(steps[4].ack, 1101);
  assert.equal(steps[6].ack, 1102);
  assert.equal(steps.at(-1).ack, 5002);
  assert.equal(steps.at(-1).client, "TIME-WAIT");
  // Sequence numbers wrap at 2^32.
  assert.equal(handshake(4294967295, 0)[1].ack, 0);
  assert.throws(() => handshake(-1, 0), /32 bits/);
});

test("TCP retransmits until delivery while UDP just loses data", () => {
  const clean = transfer({ protocol: "tcp", count: 5, loss: 0, delay: 10 });
  assert.equal(clean.totals.sent, 5);
  assert.equal(clean.totals.time, 100);
  assert.equal(clean.complete, true);
  const lossy = { count: 20, loss: 0.3, delay: 10, seed: 3 };
  const udp = transfer({ protocol: "udp", ...lossy });
  assert.equal(udp.totals.retransmissions, 0);
  assert.equal(udp.totals.received + udp.totals.lost, 20);
  const tcp = transfer({ protocol: "tcp", ...lossy });
  assert.ok(tcp.totals.retransmissions > 0);
  if (tcp.complete)
    assert.deepEqual(
      tcp.delivered,
      [...Array(20).keys()].map((i) => i + 1),
    );
  assert.deepEqual(transfer({ protocol: "tcp", ...lossy }), tcp);
  assert.throws(() =>
    transfer({ protocol: "tcp", count: 0, loss: 0, delay: 1 }),
  );
});

test("DHCP scope, DNS cache and HTTP/TLS scenarios behave as taught", () => {
  const scope = app.dhcpScope({
    network: "192.0.2.0/24",
    gateway: "192.0.2.1",
    dns: "192.0.2.53",
    leaseHours: 8,
  });
  assert.equal(scope.ip, "192.0.2.2");
  assert.equal(scope.t1, scope.lease / 2);
  assert.equal(scope.t2, scope.lease * 0.875);
  assert.throws(() =>
    app.dhcpScope({
      network: "192.0.2.0/24",
      gateway: "198.51.100.1",
      dns: "192.0.2.53",
      leaseHours: 8,
    }),
  );
  assert.deepEqual(
    app.dhcpSteps(scope).map((s) => s.name),
    ["DHCPDISCOVER", "DHCPOFFER", "DHCPREQUEST", "DHCPACK"],
  );

  const first = app.resolve("www.example.com", "AAAA", {}, 0);
  assert.equal(first.fromCache, false);
  assert.equal(first.answer, "2001:db8::80");
  assert.ok(first.steps.some((s) => s.to === "root"));
  const cached = app.resolve("www.example.com", "AAAA", first.cache, 100);
  assert.equal(cached.fromCache, true);
  assert.equal(cached.remaining, 200);
  const expired = app.resolve("www.example.com", "AAAA", first.cache, 301);
  assert.equal(expired.fromCache, false);
  assert.ok(!expired.steps.some((s) => s.to === "root"));

  const head = app.httpExchange({ method: "HEAD", path: "/", status: 200 });
  assert.equal(head.headOmitsBody, true);
  assert.equal(head.safe, true);
  const moved = app.httpExchange({ method: "GET", path: "/a", status: 301 });
  assert.match(moved.response, /Location: https:\/\/www\.example\.com\/a/);
  const post = app.httpExchange({ method: "POST", path: "/", status: 200 });
  assert.equal(post.safe, false);
  assert.equal(post.idempotent, false);
  assert.equal(
    app.httpExchange({ method: "PUT", path: "/", status: 200 }).idempotent,
    true,
  );
  assert.throws(() =>
    app.httpExchange({ method: "GET", path: "x y", status: 200 }),
  );

  assert.ok(app.tlsSteps("valid").some((s) => s.from === "both"));
  const expiredCert = app.tlsSteps("expired");
  assert.equal(expiredCert.at(-1).failed, true);
  assert.ok(!expiredCert.some((s) => s.from === "both"));
});

test("encapsulation uses real header sizes and the Ethernet minimum", () => {
  const tiny = encapsulate("A", "tcp");
  assert.deepEqual(
    [tiny.segment, tiny.packet, tiny.padding, tiny.frame],
    [21, 41, 5, 64],
  );
  const udp = encapsulate("hello", "udp");
  assert.deepEqual(
    [udp.segment, udp.packet, udp.padding, udp.frame],
    [13, 33, 13, 64],
  );
  const big = encapsulate("x".repeat(MAX_MESSAGE_BYTES), "tcp");
  assert.equal(big.padding, 0);
  assert.equal(big.frame, MAX_MESSAGE_BYTES + 58);
  assert.equal(big.bits, (big.frame + 8) * 8);
  assert.deepEqual(
    big.steps.map((s) => s.layer),
    ["Aplicação", "Transporte", "Rede", "Enlace", "Física"],
  );
  assert.equal(utf8Length("ç"), 2);
  assert.throws(() => encapsulate(""), /ao menos/);
  assert.throws(
    () => encapsulate("x".repeat(MAX_MESSAGE_BYTES + 1)),
    /use até/,
  );
});

test("header layout splits fields across 32-bit rows", () => {
  const fields = [{ size: 16 }, { size: 48 }, { size: 4 }, { variable: true }];
  const segments = layoutFields(fields);
  assert.deepEqual(
    segments.map(({ row, column, span, rows, parts }) => [
      row,
      column,
      span,
      rows,
      parts,
    ]),
    [
      [0, 0, 16, 1, 1],
      [0, 16, 16, 1, 2],
      [1, 0, 32, 1, 2],
      [2, 0, 4, 1, 1],
      [3, 0, 32, 1, 1],
    ],
  );
  assert.deepEqual(
    offsets(fields).map((o) => o.offset),
    [0, 16, 64, 68],
  );
  // Every full row of the fixed IPv4 and TCP headers adds up to 32 bits.
  for (const id of ["ipv4", "tcp", "udp"]) {
    const fixed = headers[id].fields.filter((f) => !f.optional && !f.variable);
    const rows = new Map();
    for (const s of layoutFields(fixed))
      for (let r = s.row; r < s.row + s.rows; r += 1)
        rows.set(r, (rows.get(r) || 0) + s.span);
    for (const [row, bits] of rows)
      assert.equal(bits, 32, `${id} linha ${row}`);
  }
});
