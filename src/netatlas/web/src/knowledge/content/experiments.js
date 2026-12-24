/**
 * Real experiments. Each one reuses an existing NetAtlas tool: `runner` embeds
 * the same diagnostic form and API call as the tool page (same authorization
 * scope, consent checkbox, timeouts and rate limits); `tool` sends the user to
 * the tool itself. Nothing runs without an explicit click.
 */
export const experiments = [
  {
    id: "discovery",
    title: "Descoberta de dispositivos",
    tool: "devices",
    article: "data-link/arp-e-ndp",
    lab: "arp",
    summary:
      "Leia o inventário passivo montado a partir do cache de vizinhos (ARP/NDP) do servidor.",
    steps: [
      "Abra Dispositivos e clique em Atualizar inventário passivo.",
      "Compare cada linha (IP, MAC, fabricante estimado) com o que você aprendeu sobre a tabela ARP.",
      "Note que só aparecem vizinhos que trocaram tráfego recentemente com o servidor.",
    ],
    fields: [
      ["IP", "Endereço da camada de rede aprendido no cache de vizinhos."],
      [
        "MAC",
        "Endereço de enlace associado; pode ser aleatório (privacidade) em celulares e notebooks.",
      ],
      [
        "Fabricante",
        "Estimativa pelo OUI (três primeiros bytes do MAC); não é prova de identidade.",
      ],
    ],
    limits: [
      "Não há varredura ativa: um cache vazio não prova que a rede está vazia.",
      "Dispositivos atrás de um roteador não aparecem, porque ARP e NDP não atravessam roteadores.",
    ],
  },
  {
    id: "icmp",
    title: "Diagnóstico ICMP (ping)",
    runner: "ping",
    tool: "diagnostics",
    article: "network/icmp",
    lab: "ttl",
    summary:
      "Envie um Echo Request ICMP a um destino autorizado e leia a resposta real.",
    steps: [
      "Digite um IP dentro do escopo autorizado no servidor.",
      "Marque a confirmação de autorização e clique em Executar diagnóstico.",
      "Leia a interpretação abaixo do resultado: fatos, possíveis causas e limites.",
    ],
    fields: [
      [
        "Respostas recebidas",
        "Quantos Echo Reply voltaram para os Echo Request enviados.",
      ],
      ["Latência", "Tempo de ida e volta (RTT) medido pelo servidor NetAtlas."],
      ["Perda", "Percentual de pedidos sem resposta dentro do timeout."],
    ],
    limits: [
      "Firewalls frequentemente descartam ICMP: ausência de resposta não prova que o host está desligado.",
    ],
  },
  {
    id: "latency",
    title: "Latência e perda",
    runner: "ping",
    tool: "latency",
    article: "performance/atrasos",
    lab: "performance",
    summary:
      "Meça o RTT até um destino autorizado e relacione-o com os atrasos estudados.",
    steps: [
      "Execute o ping para um destino autorizado.",
      "Compare o RTT com o atraso de propagação estimado no laboratório de desempenho.",
      "Execute novamente em momentos diferentes e observe a variação.",
    ],
    fields: [
      [
        "Latência mínima, média e máxima",
        "Estatísticas do RTT das respostas recebidas.",
      ],
      ["Jitter", "Variação do atraso; exige duas ou mais respostas."],
      ["Perda de pacotes", "Proporção de pedidos sem resposta."],
    ],
    limits: [
      "A API atual envia um Echo por execução; o jitter só aparece quando há duas ou mais respostas.",
    ],
  },
  {
    id: "traceroute",
    title: "Traceroute",
    runner: "trace",
    tool: "routes",
    article: "network/ttl-e-traceroute",
    lab: "ttl",
    summary:
      "Descubra os saltos até um destino autorizado usando TTL crescente.",
    steps: [
      "Autorize no servidor as portas UDP usadas pelo traceroute (33434 em diante).",
      "Informe o destino e o máximo de saltos.",
      "Cada linha é um roteador que respondeu com ICMP Time Exceeded.",
    ],
    fields: [
      ["Salto", "Valor do TTL usado na sonda."],
      [
        "Respostas",
        "Endereço que respondeu e o tempo; * indica ausência de resposta.",
      ],
    ],
    limits: [
      "Roteadores podem não responder ou limitar ICMP; um * não significa que o caminho está quebrado.",
      "Caminhos de ida e de volta podem ser diferentes, e o balanceamento pode alternar rotas.",
    ],
  },
  {
    id: "subnet",
    title: "Calculadora de sub-redes",
    tool: "ip-tools",
    article: "network/subnetting-cidr-vlsm",
    lab: "subnetting",
    summary:
      "Use o motor de cálculo do servidor para conferir o que você fez no laboratório.",
    steps: [
      "Resolva uma sub-rede no laboratório de subnetting.",
      "Clique em Conferir com o motor no próprio laboratório, ou abra Sub-redes.",
      "Compare rede, máscara, broadcast e quantidade de hosts.",
    ],
    fields: [
      ["Rede", "Endereço de rede com o prefixo."],
      ["Broadcast", "Último endereço da sub-rede IPv4; não existe em IPv6."],
      [
        "Hosts utilizáveis",
        "Endereços atribuíveis segundo a política do motor.",
      ],
    ],
    limits: ["O cálculo é local ao servidor e não gera tráfego de rede."],
  },
  {
    id: "tcp",
    title: "Conexão TCP",
    runner: "tcp",
    tool: "services",
    article: "transport/conexao-tcp",
    lab: "tcp-handshake",
    summary:
      "Tente abrir uma conexão TCP (three-way handshake) em uma porta autorizada.",
    steps: [
      "Informe o IP e a porta autorizados.",
      "Execute e observe o estado: conectado, recusado ou timeout.",
      "Relacione cada estado à troca SYN, SYN-ACK, ACK ou RST estudada.",
    ],
    fields: [
      [
        "Estado",
        "connected: o handshake terminou; refused: chegou um RST; timeout: nenhuma resposta.",
      ],
      ["Tempo da verificação", "Tempo até o handshake terminar ou falhar."],
    ],
    limits: [
      "Porta aberta não significa serviço vulnerável; porta fechada não diz nada sobre o restante do host.",
    ],
  },
  {
    id: "dns",
    title: "Consulta DNS",
    runner: "dns",
    tool: "services",
    article: "application/dns",
    lab: "dns",
    summary:
      "Pergunte a um servidor DNS autorizado pelos registros A, AAAA, CNAME, MX e TXT de um domínio.",
    steps: [
      "Informe o IP do servidor DNS autorizado e o domínio.",
      "Execute; o motor consulta os tipos A, AAAA, CNAME, MX e TXT.",
      "Leia cada tipo: estado, tempo e registros, e relacione com a resolução estudada.",
    ],
    fields: [
      ["Tipo", "Tipo do registro consultado (A, AAAA, CNAME, MX, TXT)."],
      [
        "Estado",
        "ok, sem dados (no_data), domínio inexistente (nxdomain), timeout ou recusado.",
      ],
      ["Registros", "Valores devolvidos; cada um tem um TTL de cache."],
    ],
    limits: [
      "O motor consulta sempre o mesmo conjunto de tipos; não há escolha individual de tipo nesta versão.",
      "A resposta reflete o servidor consultado, que pode ter cache ou visão diferente de outros resolvedores.",
    ],
  },
  {
    id: "http",
    title: "Diagnóstico HTTP",
    runner: "http",
    tool: "services",
    article: "application/http",
    lab: "http",
    summary:
      "Envie um GET / a um servidor autorizado e leia o código de status.",
    steps: [
      "Informe o IP e a porta autorizados (HTTP ou HTTPS).",
      "Execute e observe as etapas: conexão TCP, TLS (em HTTPS) e resposta HTTP.",
      "Interprete o código de status com a tabela do laboratório HTTP.",
    ],
    fields: [
      [
        "Código HTTP",
        "Classe 2xx sucesso, 3xx redirecionamento, 4xx erro do cliente, 5xx erro do servidor.",
      ],
      ["Estado", "Resultado do diagnóstico, que é diferente do código HTTP."],
    ],
    limits: ["O motor usa o caminho / e não segue redirecionamentos."],
  },
  {
    id: "tls",
    title: "Verificação TLS",
    runner: "tls",
    tool: "security",
    article: "security/certificados-e-pki",
    lab: "tls",
    summary:
      "Faça um handshake TLS real e verifique cadeia, nome e validade do certificado.",
    steps: [
      "Informe o IP e a porta TLS autorizados.",
      "Execute e leia a versão negociada, a validade e a verificação da cadeia.",
      "Compare com as etapas do laboratório TLS.",
    ],
    fields: [
      ["Estado", "verified, certificate_invalid ou handshake_error."],
      ["Versão TLS", "Versão negociada no handshake."],
      [
        "Dias até expirar",
        "Calculado a partir do campo notAfter do certificado.",
      ],
    ],
    limits: [
      "A verificação usa o IP literal como nome; certificados emitidos só para nomes DNS falham na checagem de nome.",
    ],
  },
  {
    id: "pcap",
    title: "Análise de arquivos PCAP",
    tool: "packets",
    article: "architecture/encapsulamento",
    lab: "encapsulation",
    summary:
      "Importe um PCAP seu e veja as camadas e cabeçalhos de cada pacote.",
    steps: [
      "Gere uma captura pequena em uma rede sua, ou use um arquivo sintético.",
      "Abra Análise de pacotes, escolha o arquivo e clique em Analisar arquivo.",
      "Para cada pacote, identifique Ethernet, IP e TCP/UDP: o encapsulamento real.",
    ],
    fields: [
      ["Origem e destino", "Endereços IP e portas de transporte."],
      ["Flags", "Bits de controle TCP observados, como SYN e ACK."],
    ],
    limits: [
      "Apenas PCAP clássico até 1.125.000 bytes. Não compartilhe capturas com dados de terceiros.",
    ],
  },
  {
    id: "capture",
    title: "Captura de pacotes",
    tool: "packets",
    article: "architecture/encapsulamento",
    lab: "encapsulation",
    summary: "Captura ao vivo não está disponível pela API desta versão.",
    steps: [
      "Use o helper restrito da CLI (netatlas packets capture, apenas SYN IPv4 sem payload) ou uma ferramenta própria, como Wireshark ou tcpdump, em uma rede sob sua responsabilidade.",
      "Salve no formato PCAP clássico.",
      "Importe o arquivo em Análise de pacotes.",
    ],
    fields: [],
    limits: [
      "Pendência registrada: a captura existe apenas como helper restrito da CLI; a API e a interface web não a expõem, porque exigiria privilégios de captura que a aplicação web não deve ter.",
    ],
  },
  {
    id: "interfaces",
    title: "Monitoramento de interfaces",
    tool: "monitoring",
    article: "performance/largura-de-banda-e-throughput",
    lab: "performance",
    summary:
      "Configure interfaces locais e acompanhe taxas observadas e utilização.",
    steps: [
      "Em Monitoramento, informe até duas interfaces locais do servidor.",
      "Salve e execute um ciclo em Nova verificação.",
      "Compare a taxa observada com a capacidade da interface.",
    ],
    fields: [
      [
        "Taxa observada",
        "Bytes por segundo entre duas leituras dos contadores da interface.",
      ],
      [
        "Utilização",
        "Taxa observada dividida pela velocidade informada pelo sistema.",
      ],
    ],
    limits: [
      "Taxa observada não é a largura de banda disponível nem o throughput fim a fim.",
    ],
  },
];

export const experimentById = new Map(experiments.map((e) => [e.id, e]));
