// The diagnostic interpretation is rule-based. Besides the readings for each
// result kind, two invariants must hold: silence to ICMP never concludes that
// a device is off, and an open port never concludes that a service is
// vulnerable.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  httpStatusText,
  interpret,
  interpretMeasure,
} from "../../src/netatlas/web/src/interpret.js";

const sentences = (r) => [
  ...r.facts,
  ...r.causes,
  ...r.inconclusive,
  ...r.limits,
];

test("ICMP silence is inconclusive, never proof that the device is off", () => {
  const r = interpret({
    sent: 4,
    received: 0,
    packet_loss_percent: 100,
  });
  assert.ok(
    r.inconclusive.some((s) =>
      /não prova que o equipamento está desligado/.test(s),
    ),
  );
  for (const fact of r.facts)
    assert.doesNotMatch(fact, /desligad|offline|inativ/i);
  // Being off is only ever offered as one possible cause among others.
  const off = r.causes.filter((s) => /desligad/.test(s));
  assert.ok(off.length <= 1);
  assert.ok(r.causes.some((s) => /[Ff]irewall/.test(s)));
  assert.ok(r.learn.some(([, href]) => href === "#labs/real/tcp"));
});

test("an open port is never reported as a vulnerability", () => {
  const r = interpret({ status: "connected", port: 443, connect_ms: 12.4 });
  assert.match(r.facts[0], /handshake concluído em 12,4 ms/);
  for (const s of sentences(r))
    if (/vulnerab/i.test(s)) assert.match(s, /não indica vulnerabilidade/);
  assert.ok(r.inconclusive.some((s) => /não indica vulnerabilidade/.test(s)));
});

test("ping with replies reports RTT, loss, jitter and sample limits", () => {
  const r = interpret({
    sent: 4,
    received: 3,
    rtt_avg_ms: 45,
    packet_loss_percent: 25,
    delay_variation_ms: 3.2,
  });
  assert.ok(r.facts.some((s) => /3 de 4/.test(s)));
  assert.ok(r.facts.some((s) => /Perda de 25%/.test(s)));
  assert.ok(r.facts.some((s) => /Jitter de 3,2 ms/.test(s)));
  assert.ok(r.causes.some((s) => /Entre 30 e 150 ms/.test(s)));
  assert.ok(r.limits.some((s) => /Com 4 amostra/.test(s)));
  const single = interpret({
    sent: 1,
    received: 1,
    rtt_avg_ms: 0.4,
    packet_loss_percent: 0,
  });
  assert.ok(single.limits.some((s) => /jitter exige duas/.test(s)));
});

test("TCP refusal and timeout lead to different readings", () => {
  const refused = interpret({ status: "refused", port: 22 });
  assert.match(refused.facts[0], /RST/);
  const timeout = interpret({ status: "timeout", port: 22 });
  assert.ok(
    timeout.inconclusive.some((s) =>
      /não distingue entre filtragem e indisponibilidade/.test(s),
    ),
  );
});

test("traceroute silent hops are inconclusive", () => {
  const r = interpret({
    hops: [
      { probes: [{ address: "192.0.2.1" }] },
      { probes: [{ address: null }, { address: null }] },
    ],
    destination_responded: false,
  });
  assert.ok(r.facts[0].startsWith("2 salto(s)"));
  assert.ok(r.inconclusive.some((s) => /1 salto\(s\) sem resposta/.test(s)));
  assert.ok(
    r.inconclusive.some((s) => /não respondeu dentro do limite/.test(s)),
  );
});

test("DNS answers are read per record type", () => {
  const r = interpret({
    queries: {
      A: { status: "ok", records: [{ value: "192.0.2.80", ttl: 300 }] },
      AAAA: { status: "no_data" },
      MX: { status: "nxdomain" },
      TXT: { status: "timeout" },
    },
  });
  assert.ok(r.facts.some((s) => /^A: 1 registro/.test(s)));
  assert.ok(r.facts.some((s) => /TTL de 300 s/.test(s)));
  assert.ok(r.facts.some((s) => /AAAA: o nome existe/.test(s)));
  assert.ok(r.facts.some((s) => /NXDOMAIN/.test(s)));
  assert.ok(r.causes.some((s) => /inalcançável/.test(s)));
});

test("TLS and HTTP readings cover certificates, versions and status codes", () => {
  const expiring = interpret({
    status: "verified",
    version: "TLSv1.3",
    expires_in_days: 12.7,
  });
  assert.ok(expiring.facts.some((s) => /expira em 12 dia/.test(s)));
  const old = interpret({
    status: "verified",
    version: "TLSv1.1",
    expires_in_days: 90,
  });
  assert.ok(old.causes.some((s) => /RFC 8996/.test(s)));
  const invalid = interpret({
    status: "certificate_invalid",
    error: "self-signed",
  });
  assert.ok(invalid.limits.some((s) => /IP literal/.test(s)));

  const web = interpret({
    tcp: { status: "connected" },
    tls: { status: "verified", version: "TLSv1.3", expires_in_days: 200 },
    http: { http_status: 404 },
  });
  assert.ok(web.facts.some((s) => /TLS: Handshake concluído/.test(s)));
  assert.ok(web.facts.some((s) => /404 Not Found/.test(s)));
  assert.ok(web.inconclusive.length > 0);
  const noTcp = interpret({
    tcp: { status: "timeout" },
    http: { status: "skipped" },
  });
  assert.ok(noTcp.facts.some((s) => /não houve troca HTTP/.test(s)));

  assert.match(httpStatusText(418), /^418: 4xx/);
  assert.match(httpStatusText(599), /^599: 5xx/);
  assert.equal(interpret(null), null);
  assert.equal(interpret({ unrelated: true }), null);
});

test("a value written in a question gets the same rules, without claiming a measurement", () => {
  const loss = interpretMeasure({ metric: "loss", value: 10 });
  const measured = interpret({
    sent: 10,
    received: 9,
    packet_loss_percent: 10,
  });
  assert.ok(measured.facts.includes(loss.facts[0]));
  assert.deepEqual(loss.causes, [measured.causes.at(-1)]);
  assert.ok(loss.limits.some((s) => /não medido agora/.test(s)));
  assert.match(
    interpretMeasure({ metric: "http", value: 503 }).facts[0],
    /503 Service Unavailable/,
  );
  assert.match(
    interpretMeasure({ metric: "dns", value: "nxdomain" }).facts[0],
    /NXDOMAIN/,
  );
  assert.match(
    interpretMeasure({ metric: "tcp", value: "refused" }).facts[0],
    /RST/,
  );
});

test("total loss stays inconclusive and unknown metrics give no reading", () => {
  const total = interpretMeasure({ metric: "loss", value: 100 });
  assert.ok(total.inconclusive.some((s) => /não prova/.test(s)));
  assert.equal(interpretMeasure({ metric: "outra", value: 1 }), null);
  assert.equal(interpretMeasure(null), null);
});
