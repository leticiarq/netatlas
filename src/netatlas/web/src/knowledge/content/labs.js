/**
 * Simulated laboratories. Each one runs entirely in the browser, sends no
 * traffic and changes no configuration; the page labels it as a simulation.
 * `articles` and `protocols` link theory; `tools` link the real experiment.
 */
export const labs = [
  {
    id: "osi",
    number: 1,
    title: "Modelo OSI",
    summary: "Explore cada camada do OSI e sua correspondência no TCP/IP.",
    objective:
      "Reconhecer a responsabilidade de cada camada, os protocolos e equipamentos típicos e a unidade de dados que ela manipula.",
    concepts: [
      "Modelo OSI",
      "Modelo TCP/IP",
      "Unidade de dados (PDU)",
      "Serviço entre camadas",
    ],
    instructions: [
      "Selecione uma camada na coluna do modelo OSI.",
      "Leia a responsabilidade, os protocolos, os equipamentos e a unidade de dados.",
      "Compare com a camada equivalente do TCP/IP, destacada na coluna ao lado.",
    ],
    articles: ["architecture/modelo-osi", "architecture/modelo-tcp-ip"],
    protocols: ["ethernet", "ipv4", "tcp", "http"],
    tools: ["packets"],
  },
  {
    id: "encapsulation",
    number: 2,
    title: "Encapsulamento",
    summary: "Acompanhe uma mensagem descendo e subindo a pilha de protocolos.",
    objective:
      "Ver como cada camada acrescenta o próprio cabeçalho na origem e o remove no destino.",
    concepts: [
      "Encapsulamento",
      "Desencapsulamento",
      "Cabeçalho",
      "Payload",
      "Segmento",
      "Datagrama",
      "Pacote",
      "Quadro",
    ],
    instructions: [
      "Digite uma mensagem curta e escolha o transporte (TCP ou UDP).",
      "Use Avançar e Voltar para passar pelas etapas; o sentido pode ser envio ou recepção.",
      "Selecione um cabeçalho para ver sua função e os valores de exemplo.",
    ],
    articles: ["architecture/encapsulamento", "architecture/unidades-de-dados"],
    protocols: ["tcp", "udp", "ipv4", "ethernet"],
    tools: ["packets"],
  },
  {
    id: "subnetting",
    number: 3,
    title: "Subnetting",
    summary: "Veja os bits de rede e de host de um endereço IPv4 ou IPv6.",
    objective:
      "Relacionar o prefixo à máscara, ao endereço de rede, ao intervalo de endereços e à quantidade de endereços.",
    concepts: [
      "Prefixo",
      "Máscara",
      "Endereço de rede",
      "Broadcast IPv4",
      "CIDR",
    ],
    instructions: [
      "Digite um endereço IPv4 ou IPv6 e um prefixo (ou uma máscara IPv4).",
      "Os resultados e a representação binária são atualizados enquanto você digita.",
      "Use Conferir com o motor para comparar com o cálculo real do servidor NetAtlas.",
    ],
    articles: [
      "network/enderecamento-ipv4",
      "network/subnetting-cidr-vlsm",
      "network/ipv6",
    ],
    protocols: ["ipv4", "ipv6"],
    tools: ["ip-tools"],
  },
  {
    id: "arp",
    number: 4,
    title: "ARP",
    summary: "Descubra o MAC de um destino local ou do gateway.",
    objective:
      "Entender quando um host envia um ARP Request, quem responde e qual MAC vai no quadro.",
    concepts: [
      "ARP Request",
      "ARP Reply",
      "Broadcast",
      "Tabela ARP",
      "Gateway padrão",
    ],
    instructions: [
      "Escolha a origem e o destino. O destino pode estar na mesma rede ou na Internet.",
      "Avance as etapas e observe o broadcast, a resposta e a tabela ARP.",
      "Repita com a tabela já preenchida para ver que não há nova consulta.",
    ],
    articles: ["data-link/arp-e-ndp", "network/camada-de-rede"],
    protocols: ["arp", "ethernet", "ndp"],
    tools: ["devices"],
  },
  {
    id: "dhcp",
    number: 5,
    title: "DHCP",
    summary: "Siga o processo DORA e veja a configuração recebida.",
    objective:
      "Reconhecer as quatro mensagens do DHCP e a configuração entregue ao cliente.",
    concepts: [
      "Discover",
      "Offer",
      "Request",
      "Acknowledge",
      "Concessão (lease)",
    ],
    instructions: [
      "Ajuste o escopo do servidor DHCP simulado.",
      "Avance pelas quatro mensagens DORA.",
      "Ao final, leia a configuração recebida e o tempo de concessão.",
    ],
    articles: ["application/dhcp"],
    protocols: ["dhcp", "udp"],
    tools: ["devices"],
  },
  {
    id: "tcp-handshake",
    number: 6,
    title: "TCP three-way handshake",
    summary: "Abra e encerre uma conexão TCP passo a passo.",
    objective:
      "Acompanhar números de sequência, confirmações e estados durante a abertura e o encerramento de uma conexão.",
    concepts: ["SYN", "SYN-ACK", "ACK", "FIN", "Estados TCP", "ISN"],
    instructions: [
      "Defina os números de sequência iniciais do cliente e do servidor.",
      "Avance as mensagens da abertura e, em seguida, do encerramento.",
      "Selecione uma mensagem para ver flags, seq e ack e os estados de cada lado.",
    ],
    articles: ["transport/conexao-tcp", "transport/tcp"],
    protocols: ["tcp"],
    tools: ["services"],
  },
  {
    id: "tcp-udp",
    number: 7,
    title: "TCP versus UDP",
    summary: "Compare um transporte confiável com um sem garantias.",
    objective:
      "Observar o efeito de perda e atraso em um modelo simplificado de TCP e de UDP.",
    concepts: [
      "Entrega confiável",
      "Retransmissão",
      "ACK",
      "Entrega ordenada",
      "Datagrama",
    ],
    instructions: [
      "Escolha a quantidade de segmentos, a perda, o atraso e a semente.",
      "Execute a simulação com TCP e depois com UDP mantendo a mesma semente.",
      "Compare enviados, recebidos, perdas, ACKs, retransmissões e ordem de entrega.",
    ],
    articles: [
      "transport/tcp-vs-udp",
      "transport/entrega-confiavel",
      "transport/udp",
    ],
    protocols: ["tcp", "udp", "quic"],
    tools: ["services"],
  },
  {
    id: "dns",
    number: 8,
    title: "DNS",
    summary:
      "Resolva um nome passando por resolvedor, raiz, TLD e autoritativo.",
    objective:
      "Entender a resolução iterativa feita pelo resolvedor recursivo e o efeito do cache.",
    concepts: [
      "Resolvedor recursivo",
      "Servidor raiz",
      "TLD",
      "Servidor autoritativo",
      "Cache e TTL",
    ],
    instructions: [
      "Escolha um nome e o tipo de registro.",
      "Avance a resolução passo a passo.",
      "Repita a consulta para ver a resposta vinda do cache, ou limpe o cache.",
    ],
    articles: ["application/dns"],
    protocols: ["dns", "udp"],
    tools: ["services"],
  },
  {
    id: "ttl",
    number: 9,
    title: "ICMP e TTL",
    summary: "Veja o TTL diminuir a cada roteador até gerar Time Exceeded.",
    objective:
      "Relacionar o TTL (IPv4) ou Hop Limit (IPv6) ao funcionamento do traceroute.",
    concepts: ["TTL", "Hop Limit", "ICMP Time Exceeded", "Traceroute"],
    instructions: [
      "Escolha o TTL inicial e a quantidade de roteadores até o destino.",
      "Avance salto a salto e observe o valor do TTL.",
      "Quando o TTL chegar a zero, leia a mensagem ICMP gerada.",
    ],
    articles: ["network/ttl-e-traceroute", "network/icmp"],
    protocols: ["icmp", "icmpv6", "ipv4"],
    tools: ["routes"],
  },
  {
    id: "routing",
    number: 10,
    title: "Roteamento",
    summary: "Calcule o menor caminho com Dijkstra em uma topologia pequena.",
    objective:
      "Ver como um algoritmo de estado de enlace escolhe o caminho de menor custo e reage a mudanças.",
    concepts: [
      "Dijkstra",
      "Custo de enlace",
      "Estado de enlace",
      "Menor caminho",
    ],
    instructions: [
      "Escolha origem e destino.",
      "Altere custos ou desative enlaces.",
      "Acompanhe a tabela de distâncias e o caminho escolhido.",
    ],
    articles: ["network/roteamento", "network/protocolos-de-roteamento"],
    protocols: ["ospf", "rip", "bgp"],
    tools: ["routes"],
  },
  {
    id: "http",
    number: 11,
    title: "HTTP",
    summary:
      "Monte requisições e leia respostas com diferentes códigos de status.",
    objective:
      "Reconhecer método, URL, cabeçalhos, corpo e código de status de uma troca HTTP.",
    concepts: ["Método", "URL", "Cabeçalhos", "Código de status", "Corpo"],
    instructions: [
      "Escolha o método, o caminho e o cenário de resposta.",
      "Leia a mensagem de requisição e a de resposta geradas.",
      "Consulte a explicação do código de status selecionado.",
    ],
    articles: ["application/http", "application/https"],
    protocols: ["http", "https"],
    tools: ["services"],
  },
  {
    id: "tls",
    number: 12,
    title: "TLS",
    summary:
      "Percorra um handshake TLS 1.3 simplificado e a validação do certificado.",
    objective:
      "Entender a negociação, a autenticação do servidor, o acordo de chaves e quando a validação falha.",
    concepts: [
      "ClientHello",
      "ServerHello",
      "Certificado",
      "Cadeia de confiança",
      "Chaves de sessão",
    ],
    instructions: [
      "Escolha uma situação do certificado (válido, expirado, nome diferente, emissor desconhecido).",
      "Avance as etapas do handshake.",
      "Veja em que etapa a conexão continua ou é interrompida.",
    ],
    articles: [
      "security/tls",
      "security/certificados-e-pki",
      "application/https",
    ],
    protocols: ["tls", "https"],
    tools: ["security"],
  },
  {
    id: "performance",
    number: 13,
    title: "Desempenho de redes",
    summary:
      "Calcule atrasos de transmissão, propagação, fila e processamento.",
    objective:
      "Distinguir latência, largura de banda e throughput com fórmulas e unidades explícitas.",
    concepts: [
      "Atraso de transmissão",
      "Atraso de propagação",
      "Atraso de fila",
      "Throughput",
    ],
    instructions: [
      "Ajuste o tamanho dos dados, a taxa, a distância e a velocidade de propagação.",
      "Inclua atrasos de fila e de processamento.",
      "Compare os termos e veja qual domina o atraso total.",
    ],
    articles: [
      "performance/atrasos",
      "performance/largura-de-banda-e-throughput",
    ],
    protocols: ["icmp"],
    tools: ["latency"],
  },
  {
    id: "nat",
    number: 14,
    title: "NAT e PAT",
    summary: "Traduza endereços e portas internos em um roteador doméstico.",
    objective:
      "Entender a tabela de tradução e como as respostas voltam ao host interno correto.",
    concepts: ["NAT", "PAT (NAPT)", "Endereço privado", "Tabela de tradução"],
    instructions: [
      "Escolha um host interno e o destino externo.",
      "Envie conexões e observe as entradas criadas na tabela de tradução.",
      "Envie a resposta e veja a tradução reversa; tente um pacote sem entrada.",
    ],
    articles: ["network/nat-pat", "network/enderecamento-ipv4"],
    protocols: ["ipv4", "tcp", "udp"],
    tools: ["ip-tools"],
  },
  {
    id: "vlan",
    number: 15,
    title: "VLAN",
    summary: "Separe dispositivos em VLANs e veja quando é preciso rotear.",
    objective:
      "Verificar a comunicação dentro de uma VLAN, o isolamento entre VLANs e o papel do roteamento entre VLANs.",
    concepts: [
      "VLAN",
      "Domínio de broadcast",
      "IEEE 802.1Q",
      "Roteamento entre VLANs",
    ],
    instructions: [
      "Atribua cada dispositivo a uma VLAN.",
      "Escolha origem e destino e verifique o caminho.",
      "Ative ou desative o roteamento entre VLANs.",
    ],
    articles: ["data-link/vlans", "data-link/switches"],
    protocols: ["ethernet"],
    tools: ["devices"],
  },
  {
    id: "firewall",
    number: 16,
    title: "Firewall",
    summary:
      "Avalie pacotes fictícios contra regras ordenadas e uma política padrão.",
    objective:
      "Entender que a primeira regra correspondente decide e que a política padrão cobre o restante.",
    concepts: ["Regra", "Ordem de avaliação", "Política padrão", "ACL"],
    instructions: [
      "Edite, reordene ou remova regras fictícias.",
      "Monte um pacote simulado (protocolo, origem, destino e porta).",
      "Avalie e veja qual regra decidiu. Nenhuma regra real do sistema é alterada.",
    ],
    articles: ["security/firewalls-e-segmentacao"],
    protocols: ["tcp", "udp", "icmp"],
    tools: ["security"],
  },
  {
    id: "physical",
    number: 17,
    title: "Camada física",
    summary:
      "Visualize codificação NRZ e Manchester, sinais analógicos e ruído.",
    objective:
      "Relacionar bits a sinais e calcular os limites de Nyquist e Shannon com suas hipóteses.",
    concepts: [
      "NRZ",
      "Manchester",
      "Frequência",
      "Amplitude",
      "Ruído",
      "Nyquist",
      "Shannon",
    ],
    instructions: [
      "Digite uma sequência de bits e escolha a codificação.",
      "Ajuste frequência, amplitude e ruído do sinal analógico.",
      "Calcule a taxa de Nyquist e a capacidade de Shannon.",
    ],
    articles: [
      "physical/codificacao-e-modulacao",
      "physical/capacidade-do-canal",
      "physical/sinais",
    ],
    protocols: ["ethernet"],
    tools: [],
  },
];

export const labById = new Map(labs.map((l) => [l.id, l]));
