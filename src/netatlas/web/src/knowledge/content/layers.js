/**
 * Layer models for the OSI/TCP-IP diagram and LAB-01. `tcpip` maps each OSI
 * layer to the TCP/IP (RFC 1122, four layers) layer that covers it; `five`
 * maps to the five-layer model used by Kurose & Ross.
 */
export const osiLayers = [
  {
    n: 7,
    id: "application",
    name: "Aplicação",
    tcpip: "application",
    five: "application",
    pdu: "Dados (mensagem)",
    role: "Oferece serviços de rede diretamente às aplicações: nomes, web, correio, transferência de arquivos.",
    protocols: ["HTTP", "DNS", "SMTP", "SSH", "DHCP", "SNMP"],
    equipment: ["Servidores e clientes", "Proxies e gateways de aplicação"],
    relation:
      "Usa os serviços da camada de apresentação; no TCP/IP, aplicação, apresentação e sessão são uma só camada.",
    article: "application/aplicacoes-de-rede",
  },
  {
    n: 6,
    id: "presentation",
    name: "Apresentação",
    tcpip: "application",
    five: "application",
    pdu: "Dados",
    role: "Representação dos dados: formatos, codificação de caracteres, compressão e cifragem.",
    protocols: [
      "Formatos como JSON, ASN.1 e UTF-8",
      "TLS é às vezes citado aqui, mas não se encaixa exatamente em uma camada OSI",
    ],
    equipment: ["Implementada no software das aplicações"],
    relation:
      "Não existe como camada separada no TCP/IP: as aplicações cuidam disso.",
    article: "architecture/modelo-osi",
  },
  {
    n: 5,
    id: "session",
    name: "Sessão",
    tcpip: "application",
    five: "application",
    pdu: "Dados",
    role: "Organiza o diálogo entre aplicações: abertura, sincronização e término de sessões.",
    protocols: ["RPC", "Mecanismos de sessão das próprias aplicações"],
    equipment: ["Implementada no software"],
    relation:
      "No TCP/IP, essas funções ficam com a aplicação ou com o transporte.",
    article: "architecture/modelo-osi",
  },
  {
    n: 4,
    id: "transport",
    name: "Transporte",
    tcpip: "transport",
    five: "transport",
    pdu: "Segmento (TCP) ou datagrama (UDP)",
    role: "Comunicação fim a fim entre processos: portas, multiplexação, confiabilidade, controle de fluxo e de congestionamento.",
    protocols: ["TCP", "UDP", "QUIC (sobre UDP)"],
    equipment: [
      "Hosts finais",
      "Firewalls com estado e balanceadores de carga inspecionam esta camada",
    ],
    relation:
      "Usa o serviço de melhor esforço da camada de rede para entregar dados entre processos.",
    article: "transport/servicos-de-transporte",
  },
  {
    n: 3,
    id: "network",
    name: "Rede",
    tcpip: "internet",
    five: "network",
    pdu: "Pacote (datagrama IP)",
    role: "Endereçamento lógico e encaminhamento de pacotes entre redes diferentes, salto a salto.",
    protocols: ["IPv4", "IPv6", "ICMP", "ICMPv6", "OSPF", "BGP"],
    equipment: ["Roteadores", "Switches de camada 3"],
    relation:
      "Entrega pacotes de host a host; a camada de enlace leva cada pacote por um único enlace.",
    article: "network/camada-de-rede",
  },
  {
    n: 2,
    id: "data-link",
    name: "Enlace",
    tcpip: "link",
    five: "link",
    pdu: "Quadro (frame)",
    role: "Transferência entre nós vizinhos no mesmo enlace: endereçamento MAC, acesso ao meio e detecção de erros.",
    protocols: [
      "Ethernet (IEEE 802.3)",
      "Wi-Fi (IEEE 802.11)",
      "ARP",
      "IEEE 802.1Q",
    ],
    equipment: [
      "Switches",
      "Pontes (bridges)",
      "Access points",
      "Placas de rede",
    ],
    relation:
      "Encapsula o pacote da camada de rede em quadros e usa a camada física para transmiti-los.",
    article: "data-link/ethernet",
  },
  {
    n: 1,
    id: "physical",
    name: "Física",
    tcpip: "link",
    five: "physical",
    pdu: "Bits (sinais)",
    role: "Transmissão de bits como sinais elétricos, ópticos ou de rádio: conectores, codificação e taxa.",
    protocols: [
      "Especificações físicas do Ethernet (por exemplo, 1000BASE-T)",
      "Camadas físicas do 802.11",
    ],
    equipment: ["Cabos e fibras", "Repetidores", "Hubs", "Transceptores"],
    relation:
      "No TCP/IP, fica dentro da camada de enlace (ou de acesso à rede).",
    article: "physical/sinais",
  },
];

export const tcpipLayers = [
  {
    id: "application",
    name: "Aplicação",
    covers: [7, 6, 5],
    example: "HTTP, DNS, SSH",
  },
  { id: "transport", name: "Transporte", covers: [4], example: "TCP, UDP" },
  { id: "internet", name: "Internet (rede)", covers: [3], example: "IP, ICMP" },
  {
    id: "link",
    name: "Enlace (acesso à rede)",
    covers: [2, 1],
    example: "Ethernet, Wi-Fi",
  },
];

export const fiveLayers = [
  { id: "application", name: "Aplicação", covers: [7, 6, 5] },
  { id: "transport", name: "Transporte", covers: [4] },
  { id: "network", name: "Rede", covers: [3] },
  { id: "link", name: "Enlace", covers: [2] },
  { id: "physical", name: "Física", covers: [1] },
];
