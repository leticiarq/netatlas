/**
 * Deterministic, rule-based reading of diagnostic results. Each rule looks at
 * fields the engine returned and produces plain sentences in four groups:
 * observed facts, possible causes, inconclusive points and limitations.
 * There is no model and no inference beyond these rules. Two invariants are
 * covered by tests: silence to ICMP never means "device off", and an open
 * port never means "vulnerable".
 */
const ms = (value) =>
  `${Number(value).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} ms`;

const number = (value) =>
  Number(value).toLocaleString("pt-BR", { maximumFractionDigits: 2 });

const httpCodes = {
  200: "200 OK: a requisição foi atendida e o corpo traz o recurso.",
  201: "201 Created: um recurso foi criado.",
  204: "204 No Content: sucesso sem corpo de resposta.",
  301: "301 Moved Permanently: o recurso mudou de endereço de forma permanente; o cabeçalho Location indica o novo.",
  302: "302 Found: redirecionamento temporário para o endereço em Location.",
  304: "304 Not Modified: a cópia em cache do cliente continua válida.",
  400: "400 Bad Request: o servidor não entendeu a requisição (sintaxe ou parâmetros inválidos).",
  401: "401 Unauthorized: é preciso autenticar-se; o cabeçalho WWW-Authenticate indica como.",
  403: "403 Forbidden: o servidor entendeu, mas recusa atender, mesmo com autenticação.",
  404: "404 Not Found: o servidor não encontrou o recurso pedido (ou prefere não revelar que existe).",
  405: "405 Method Not Allowed: o método não é aceito para esse recurso.",
  429: "429 Too Many Requests: limite de requisições atingido.",
  500: "500 Internal Server Error: falha inesperada no servidor.",
  502: "502 Bad Gateway: um intermediário (proxy ou gateway) recebeu resposta inválida do servidor de origem.",
  503: "503 Service Unavailable: o servidor está temporariamente indisponível, por sobrecarga ou manutenção.",
  504: "504 Gateway Timeout: um intermediário não recebeu resposta a tempo do servidor de origem.",
};

const httpClasses = [
  [200, "2xx indica sucesso."],
  [300, "3xx indica redirecionamento; o NetAtlas não segue redirecionamentos."],
  [400, "4xx indica erro atribuído ao cliente ou à requisição."],
  [500, "5xx indica erro do lado do servidor ou de um intermediário."],
];

export function httpStatusText(code) {
  if (httpCodes[code]) return httpCodes[code];
  const cls = [...httpClasses].reverse().find(([base]) => code >= base);
  return cls
    ? `${code}: ${cls[1]}`
    : `${code}: código fora das classes padronizadas.`;
}

function result() {
  return { facts: [], causes: [], inconclusive: [], limits: [], learn: [] };
}

function rttBand(value) {
  if (value < 1)
    return "Abaixo de 1 ms é típico do próprio host ou de um vizinho na mesma rede local.";
  if (value < 30)
    return "Entre 1 e 30 ms é comum em redes locais e destinos regionais.";
  if (value < 150)
    return "Entre 30 e 150 ms é comum em distâncias continentais; a propagação ocupa boa parte desse tempo.";
  return "Acima de 150 ms pode refletir longa distância, enlaces de satélite, filas cheias ou um caminho congestionado.";
}

const lossFact = (percent) =>
  `Perda de ${number(percent)}%: parte dos pedidos ficou sem resposta.`;
const lossCause =
  "Perda pode vir de filas cheias (congestionamento), interferência em enlaces sem fio ou limitação de taxa de ICMP em roteadores.";
const jitterFact = (value) =>
  `Jitter de ${ms(value)}: variação do atraso entre as respostas.`;

function noReply(r) {
  r.facts.push("Nenhuma resposta ICMP chegou dentro do timeout.");
  r.causes.push(
    "Firewall no destino ou no caminho descartando ICMP.",
    "Destino inexistente, desligado ou sem rota de volta.",
    "Perda de pacotes no caminho.",
  );
  r.inconclusive.push(
    "Ausência de resposta ICMP não prova que o equipamento está desligado: muitos hosts e firewalls descartam ICMP. Teste um serviço TCP autorizado para comparar.",
  );
  r.learn.push(["Testar uma conexão TCP", "#labs/real/tcp"]);
}

function ping(data) {
  const r = result();
  r.learn.push(
    ["O que é RTT", "#learning/performance/atrasos"],
    ["ICMP", "#protocols/icmp"],
  );
  if (data.received > 0) {
    r.facts.push(
      `Recebeu ${data.received} de ${data.sent} respostas ICMP Echo Reply: o destino respondeu ao ICMP neste momento.`,
    );
    if (typeof data.rtt_avg_ms === "number") {
      r.facts.push(
        `RTT médio de ${ms(data.rtt_avg_ms)}: tempo de ida e volta medido a partir do servidor NetAtlas, somando propagação, transmissão, filas e processamento em todo o caminho.`,
      );
      r.causes.push(rttBand(data.rtt_avg_ms));
    }
  } else {
    noReply(r);
  }
  if (data.packet_loss_percent > 0 && data.packet_loss_percent < 100)
    r.facts.push(lossFact(data.packet_loss_percent));
  if (data.packet_loss_percent > 0) r.causes.push(lossCause);
  if (typeof data.delay_variation_ms === "number") {
    r.facts.push(jitterFact(data.delay_variation_ms));
    r.learn.push(["Jitter e perda", "#learning/performance/jitter-e-perda"]);
  } else
    r.limits.push(
      `O jitter exige duas ou mais respostas; esta execução enviou ${data.sent ?? 0} pedido(s).`,
    );
  if (data.sent < 10)
    r.limits.push(
      `Com ${data.sent} amostra(s), perda e latência descrevem só este instante; não são uma estatística do enlace.`,
    );
  r.limits.push(
    "A medida parte do servidor NetAtlas, não do seu navegador; o caminho pode ser outro.",
  );
  return r;
}

function trace(data) {
  const r = result();
  r.learn.push(
    ["TTL e traceroute", "#learning/network/ttl-e-traceroute"],
    ["Simulação de TTL", "#labs/ttl"],
  );
  const hops = data.hops || [];
  r.facts.push(
    `${hops.length} salto(s) registrado(s). Cada linha corresponde a um valor de TTL: o roteador que descarta a sonda com TTL esgotado responde com ICMP Time Exceeded.`,
  );
  const silent = hops.filter((h) => h.probes.every((p) => !p.address)).length;
  if (silent)
    r.inconclusive.push(
      `${silent} salto(s) sem resposta (*). Roteadores podem não responder ou limitar ICMP; isso não prova que o caminho está quebrado.`,
    );
  if (data.destination_responded === true)
    r.facts.push("O destino respondeu: o caminho até ele foi percorrido.");
  else if (data.destination_responded === false)
    r.inconclusive.push(
      "O destino não respondeu dentro do limite de saltos ou do timeout; aumente o máximo de saltos ou verifique filtros.",
    );
  r.limits.push(
    "O caminho de volta pode ser diferente do de ida, e o balanceamento de carga pode alternar roteadores entre sondas.",
  );
  return r;
}

function tcp(data) {
  const r = result();
  r.learn.push(
    ["Conexão TCP", "#learning/transport/conexao-tcp"],
    ["Flags TCP", "#protocols/tcp"],
  );
  if (data.status === "connected") {
    r.facts.push(
      `Three-way handshake concluído${
        typeof data.connect_ms === "number" ? ` em ${ms(data.connect_ms)}` : ""
      }: chegou SYN-ACK em resposta ao SYN, e algum processo aceita conexões na porta ${data.port ?? "informada"}.`,
    );
    r.inconclusive.push(
      "Uma porta aberta não indica vulnerabilidade nem identifica com certeza o serviço que está escutando.",
    );
  } else if (data.status === "refused") {
    r.facts.push(
      "O destino respondeu com RST: há alcance até o host, mas nenhum processo aceitou conexões nessa porta.",
    );
    r.causes.push(
      "Serviço parado ou escutando em outra porta.",
      "Um firewall pode responder RST em nome do destino.",
    );
  } else if (data.status === "timeout") {
    r.facts.push("Nenhuma resposta ao SYN dentro do timeout.");
    r.causes.push(
      "Firewall descartando o SYN silenciosamente.",
      "Destino inalcançável ou desligado.",
      "Perda de pacotes no caminho.",
    );
    r.inconclusive.push(
      "Timeout não distingue entre filtragem e indisponibilidade; compare com outra porta autorizada ou com o ping.",
    );
  } else if (data.status === "dns_error") {
    r.facts.push("Não foi possível resolver o nome antes de conectar.");
  } else if (data.status === "error") {
    r.facts.push("A tentativa de conexão terminou com erro local ou de rota.");
  }
  r.limits.push(
    "O teste abre e fecha uma conexão; não envia dados da aplicação.",
  );
  return r;
}

const recordMeaning = {
  A: "Registro A associa o nome a um endereço IPv4.",
  AAAA: "Registro AAAA associa o nome a um endereço IPv6.",
  CNAME: "CNAME indica que o nome é um apelido de outro nome canônico.",
  MX: "MX lista os servidores de correio do domínio, com prioridade (menor = preferido).",
  TXT: "TXT guarda texto livre, usado por exemplo para SPF e verificação de domínio.",
};

function dns(data) {
  const r = result();
  r.learn.push(
    ["Como o DNS funciona", "#learning/application/dns"],
    ["Simulação DNS", "#labs/dns"],
  );
  for (const [type, q] of Object.entries(data.queries || {})) {
    if (q.status === "ok" && q.records?.length) {
      r.facts.push(
        `${type}: ${q.records.length} registro(s). ${recordMeaning[type] || ""}`.trim(),
      );
      const ttls = q.records
        .map((x) => x.ttl)
        .filter((x) => typeof x === "number");
      if (ttls.length)
        r.facts.push(
          `TTL de ${Math.min(...ttls)} s em ${type}: por quanto tempo resolvedores podem manter essa resposta em cache.`,
        );
    } else if (q.status === "no_data")
      r.facts.push(
        `${type}: o nome existe, mas não tem registros desse tipo (NOERROR sem respostas).`,
      );
    else if (q.status === "nxdomain")
      r.facts.push(
        `${type}: o servidor afirma que o nome não existe (NXDOMAIN).`,
      );
    else if (q.status === "timeout") {
      r.facts.push(`${type}: sem resposta dentro do timeout.`);
      r.causes.push(
        "Servidor DNS inalcançável, porta filtrada ou perda de pacotes.",
      );
    } else if (q.status === "refused")
      r.facts.push(
        `${type}: o servidor recusou a consulta (REFUSED), por política ou por não atender recursão.`,
      );
    else if (q.status) r.facts.push(`${type}: estado ${q.status}.`);
  }
  r.limits.push(
    "A resposta reflete o servidor consultado; outro resolvedor pode ter cache ou visão diferente.",
  );
  return r;
}

function tls(data, prefix = "") {
  const r = result();
  r.learn.push(
    ["Certificados e PKI", "#learning/security/certificados-e-pki"],
    ["TLS", "#protocols/tls"],
  );
  if (data.status === "verified") {
    r.facts.push(
      `${prefix}Handshake concluído${data.version ? ` com ${data.version}` : ""}; cadeia e nome verificados pelo servidor NetAtlas.`,
    );
  } else if (data.status === "certificate_invalid") {
    r.facts.push(
      `${prefix}A validação do certificado falhou${data.error ? `: ${data.error}` : ""}.`,
    );
    r.causes.push(
      "Certificado autoassinado ou de autoridade não confiável.",
      "Certificado expirado ou ainda não válido (confira também o relógio do servidor).",
      "Nome no certificado diferente do usado na conexão (aqui, o IP literal).",
    );
  } else if (data.status === "handshake_error") {
    r.facts.push(
      `${prefix}O handshake TLS não terminou${data.error ? `: ${data.error}` : ""}.`,
    );
    r.causes.push(
      "O serviço pode não falar TLS nessa porta ou não aceitar as versões oferecidas.",
    );
  }
  if (typeof data.expires_in_days === "number") {
    const days = Math.floor(data.expires_in_days);
    if (days < 0) r.facts.push(`O certificado expirou há ${-days} dia(s).`);
    else if (days < 30)
      r.facts.push(
        `O certificado expira em ${days} dia(s): planeje a renovação.`,
      );
    else r.facts.push(`O certificado ainda é válido por ${days} dias.`);
  }
  if (["TLSv1", "TLSv1.1"].includes(data.version))
    r.causes.push(
      "TLS 1.0 e 1.1 foram descontinuados (RFC 8996); prefira TLS 1.2 ou 1.3.",
    );
  r.limits.push(
    "A verificação usa o IP literal como nome; um certificado válido só para nomes DNS falha na checagem de nome.",
  );
  return r;
}

function http(data) {
  const r = result();
  r.learn.push(
    ["HTTP", "#learning/application/http"],
    ["Simulação HTTP", "#labs/http"],
  );
  if (data.tcp?.status && data.tcp.status !== "connected")
    r.facts.push(
      `A conexão TCP não foi concluída (${data.tcp.status}); não houve troca HTTP.`,
    );
  if (data.tls && !["not_applicable", "skipped"].includes(data.tls.status)) {
    const t = tls(data.tls, "TLS: ");
    r.facts.push(...t.facts);
    r.causes.push(...t.causes);
  }
  const code = data.http?.http_status;
  if (typeof code === "number") {
    r.facts.push(`Código HTTP ${httpStatusText(code)}`);
    if (code >= 400)
      r.inconclusive.push(
        "O código isolado não comprova a causa; confira os registros do servidor.",
      );
  } else if (data.http?.status && data.http.status !== "skipped")
    r.facts.push(`A troca HTTP terminou com estado ${data.http.status}.`);
  r.limits.push("O NetAtlas faz um único GET / e não segue redirecionamentos.");
  return r;
}

/** Returns the interpretation for a diagnostic result, or null. */
export function interpret(data) {
  if (!data || typeof data !== "object") return null;
  if (data.sent !== undefined && data.received !== undefined) return ping(data);
  if (Array.isArray(data.hops)) return trace(data);
  if (data.queries) return dns(data);
  if (data.http || data.tcp) return http(data);
  if (
    ["verified", "certificate_invalid", "handshake_error"].includes(data.status)
  )
    return tls(data);
  if (
    ["connected", "refused", "timeout", "error", "dns_error"].includes(
      data.status,
    )
  )
    return tcp(data);
  return null;
}

/**
 * The same rules applied to one value written in a question ("10% de perda"),
 * without a measurement behind it: `{ metric, value }` from the Atlas backend.
 */
export function interpretMeasure(measure) {
  if (!measure) return null;
  const { metric, value } = measure;
  const r = result();
  if (metric === "tcp") return tcp({ status: value });
  if (metric === "dns") return dns({ queries: { DNS: { status: value } } });
  if (metric === "http") {
    r.facts.push(`Código HTTP ${httpStatusText(value)}`);
    r.learn.push(["HTTP", "#learning/application/http"]);
    if (value >= 400)
      r.inconclusive.push(
        "O código isolado não comprova a causa; confira os registros do servidor.",
      );
    return r;
  }
  if (metric === "loss") {
    if (value >= 100) noReply(r);
    else {
      r.facts.push(lossFact(value));
      r.causes.push(lossCause);
    }
    r.learn.push(["Jitter e perda", "#learning/performance/jitter-e-perda"]);
  } else if (metric === "latency") {
    r.facts.push(`RTT de ${ms(value)}: tempo de ida e volta.`);
    r.causes.push(rttBand(value));
    r.learn.push(["O que é RTT", "#learning/performance/atrasos"]);
  } else if (metric === "jitter") {
    r.facts.push(jitterFact(value));
    r.learn.push(["Jitter e perda", "#learning/performance/jitter-e-perda"]);
  } else return null;
  r.limits.push(
    "O valor foi informado na pergunta, não medido agora. O significado depende do número de amostras, do destino e do momento do teste.",
  );
  return r;
}
