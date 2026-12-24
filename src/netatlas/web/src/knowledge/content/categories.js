/**
 * Study categories. `order` is the position in the list (the specification's
 * order); `study` is the suggested study order, a top-down path in the style
 * of Kurose & Ross: fundamentals and delays first, then application down to
 * the physical layer, then wireless, security and modern networks.
 */
export const categories = [
  {
    id: "fundamentals",
    title: "Fundamentos de redes",
    study: 1,
    description:
      "O que é uma rede, como a Internet se organiza, equipamentos, topologias, formas de comunicação e comutação.",
    keywords: ["fundamentos", "introdução", "basics", "internet"],
  },
  {
    id: "architecture",
    title: "Arquitetura de redes",
    study: 2,
    description:
      "Modelos em camadas (OSI, TCP/IP e o modelo de cinco camadas), serviços, protocolos e encapsulamento.",
    keywords: ["arquitetura", "camadas", "layers", "modelo", "osi", "tcp/ip"],
  },
  {
    id: "application",
    title: "Camada de aplicação",
    study: 4,
    description:
      "Como as aplicações conversam pela rede: DNS, DHCP, HTTP, HTTPS, correio, transferência de arquivos, acesso remoto, gerência e tempo.",
    keywords: ["aplicação", "application", "camada 7"],
  },
  {
    id: "transport",
    title: "Camada de transporte",
    study: 5,
    description:
      "Comunicação fim a fim entre processos: portas, sockets, UDP, TCP, QUIC, confiabilidade, fluxo e congestionamento.",
    keywords: ["transporte", "transport", "camada 4"],
  },
  {
    id: "network",
    title: "Camada de rede",
    study: 6,
    description:
      "Endereçamento IPv4 e IPv6, sub-redes, ICMP, NAT, encaminhamento, algoritmos e protocolos de roteamento.",
    keywords: ["rede", "network", "camada 3", "ip", "internet layer"],
  },
  {
    id: "data-link",
    title: "Camada de enlace",
    study: 7,
    description:
      "Ethernet, endereços MAC, switches, ARP e NDP, acesso ao meio, detecção de erros, VLANs e STP.",
    keywords: ["enlace", "data link", "camada 2", "link layer"],
  },
  {
    id: "physical",
    title: "Camada física",
    study: 8,
    description:
      "Sinais, meios de transmissão, codificação, modulação, multiplexação e os limites de Nyquist e Shannon.",
    keywords: ["física", "physical", "camada 1", "sinais"],
  },
  {
    id: "performance",
    title: "Desempenho de redes",
    study: 3,
    description:
      "Largura de banda, throughput, atrasos, RTT, jitter, perda, gargalos, disponibilidade e QoS.",
    keywords: ["desempenho", "performance", "métricas", "metrics"],
  },
  {
    id: "wireless",
    title: "Redes sem fio",
    study: 9,
    description:
      "IEEE 802.11, canais e frequências, sinal e interferência, roaming, WPA2/WPA3 e conceitos de 4G e 5G.",
    keywords: ["sem fio", "wireless", "wi-fi", "móvel"],
  },
  {
    id: "security",
    title: "Segurança de redes",
    study: 10,
    description:
      "Princípios, criptografia, certificados, TLS, firewalls, VPN, IDS/IPS, ataques em nível conceitual e hardening.",
    keywords: ["segurança", "security", "defesa", "cibersegurança"],
  },
  {
    id: "modern-networks",
    title: "Redes modernas",
    study: 11,
    description:
      "Virtualização, SDN, containers, nuvem, balanceamento de carga, proxy reverso e comunicação entre microsserviços.",
    keywords: ["modernas", "cloud", "containers", "sdn"],
  },
];

export const categoryById = new Map(categories.map((c) => [c.id, c]));
