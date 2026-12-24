/**
 * Contextual links from each tool page to the educational area. Every target
 * is checked by tests/frontend/knowledge-content.test.mjs, so a link here
 * always leads to content that exists.
 */
const T = {
  how: "Entenda como esta ferramenta funciona",
  protocol: "Aprenda sobre o protocolo",
  topic: "Aprenda sobre o tema",
  interpret: "Como interpretar este resultado?",
  simulate: "Experimente uma simulação",
  docs: "Consulte a documentação",
};

export const learnLinks = {
  dashboard: [
    [T.how, "#help/tools/dashboard"],
    [T.topic, "#learning/performance/atrasos"],
    [T.interpret, "#learning/performance/jitter-e-perda"],
    [T.simulate, "#labs/performance"],
    [T.docs, "#references/performance"],
  ],
  devices: [
    [T.how, "#help/tools/devices"],
    [T.protocol, "#protocols/arp"],
    [T.interpret, "#labs/real/discovery"],
    [T.simulate, "#labs/arp"],
    [T.docs, "#references/data-link"],
  ],
  "ip-tools": [
    [T.how, "#help/tools/ip-tools"],
    [T.protocol, "#protocols/ipv4"],
    [T.interpret, "#labs/real/subnet"],
    [T.simulate, "#labs/subnetting"],
    [T.docs, "#references/network"],
  ],
  routes: [
    [T.how, "#help/tools/routes"],
    [T.protocol, "#protocols/icmp"],
    [T.interpret, "#labs/real/traceroute"],
    [T.simulate, "#labs/ttl"],
    [T.docs, "#references/network"],
  ],
  diagnostics: [
    [T.how, "#help/tools/diagnostics"],
    [T.protocol, "#protocols/icmp"],
    [T.interpret, "#labs/real/icmp"],
    [T.simulate, "#labs/tcp-handshake"],
    [T.docs, "#references/network"],
  ],
  latency: [
    [T.how, "#help/tools/latency"],
    [T.protocol, "#protocols/icmp"],
    [T.interpret, "#labs/real/latency"],
    [T.simulate, "#labs/performance"],
    [T.docs, "#references/performance"],
  ],
  services: [
    [T.how, "#help/tools/services"],
    [T.protocol, "#protocols/tcp"],
    [T.interpret, "#labs/real/dns"],
    [T.simulate, "#labs/dns"],
    [T.docs, "#references/application"],
  ],
  packets: [
    [T.how, "#help/tools/packets"],
    [T.protocol, "#protocols/ethernet"],
    [T.interpret, "#labs/real/pcap"],
    [T.simulate, "#labs/encapsulation"],
    [T.docs, "#references/general"],
  ],
  monitoring: [
    [T.how, "#help/tools/monitoring"],
    [T.topic, "#learning/performance/largura-de-banda-e-throughput"],
    [T.interpret, "#labs/real/interfaces"],
    [T.simulate, "#labs/performance"],
    [T.docs, "#references/performance"],
  ],
  security: [
    [T.how, "#help/tools/security"],
    [T.protocol, "#protocols/tls"],
    [T.interpret, "#labs/real/tls"],
    [T.simulate, "#labs/tls"],
    [T.docs, "#references/security"],
  ],
  history: [
    [T.how, "#help/tools/history"],
    [T.topic, "#learning/fundamentals/protocolos-e-padroes"],
    [T.interpret, "#help/troubleshooting/servidor-nao-responde"],
  ],
  alerts: [
    [T.how, "#help/tools/alerts"],
    [T.topic, "#learning/performance/disponibilidade-e-qos"],
    [T.interpret, "#help/troubleshooting/dispositivo-desconhecido"],
    [T.docs, "#references/security"],
  ],
  settings: [
    [T.how, "#help/tools/settings"],
    [T.topic, "#learning/security/firewalls-e-segmentacao"],
    [T.docs, "#help/platform"],
  ],
};
