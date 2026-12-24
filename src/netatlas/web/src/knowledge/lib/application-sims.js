/**
 * Application-layer models for LAB-05 (DHCP), LAB-08 (DNS), LAB-11 (HTTP)
 * and LAB-12 (TLS). Names use the reserved example domains (RFC 2606) and
 * addresses the documentation ranges (RFC 5737).
 */
import { calculate } from "./subnet.js";

/* ---------- LAB-05: DHCP ---------- */

export function dhcpScope({ network, gateway, dns, leaseHours }) {
  const net = calculate(network);
  if (net.version !== 4) throw new Error("O laboratório de DHCP usa IPv4.");
  if (net.prefix > 29)
    throw new Error("Use um prefixo de /29 ou maior rede (até /8).");
  if (net.prefix < 8) throw new Error("Use um prefixo de /8 a /29.");
  for (const [label, ip] of [
    ["Gateway", gateway],
    ["DNS", dns],
  ]) {
    try {
      calculate(ip, 32);
    } catch {
      throw new Error(`${label}: endereço IPv4 inválido.`);
    }
  }
  if (calculate(gateway, net.prefix).network !== net.network)
    throw new Error("O gateway deve estar dentro da rede do escopo.");
  if (!(leaseHours >= 1 && leaseHours <= 720))
    throw new Error("Concessão entre 1 e 720 horas.");
  // First usable address after the gateway: deterministic choice for the lab.
  const candidate = calculate(gateway, net.prefix);
  const toInt = (ip) => ip.split(".").reduce((a, b) => a * 256 + Number(b), 0);
  const fromInt = (n) =>
    [24, 16, 8, 0].map((s) => Math.floor(n / 2 ** s) % 256).join(".");
  let offer = toInt(net.firstHost);
  if (offer === toInt(gateway)) offer += 1;
  if (offer > toInt(net.lastHost))
    throw new Error("Não há endereço livre no escopo.");
  return {
    ip: fromInt(offer),
    mask: net.netmask,
    prefix: net.prefix,
    gateway: candidate.address,
    dns,
    lease: leaseHours * 3600,
    t1: leaseHours * 1800,
    t2: leaseHours * 3150,
    server: gateway,
  };
}

export function dhcpSteps(config) {
  return [
    {
      name: "DHCPDISCOVER",
      from: "client",
      src: "0.0.0.0:68",
      dst: "255.255.255.255:67",
      text: "O cliente, ainda sem endereço, procura servidores com um broadcast.",
    },
    {
      name: "DHCPOFFER",
      from: "server",
      src: `${config.server}:67`,
      dst: `${config.ip}:68 (ou broadcast)`,
      text: `O servidor oferece ${config.ip}/${config.prefix} com gateway, DNS e concessão.`,
    },
    {
      name: "DHCPREQUEST",
      from: "client",
      src: "0.0.0.0:68",
      dst: "255.255.255.255:67",
      text: `O cliente pede formalmente ${config.ip}, identificando o servidor escolhido. É broadcast para que outros servidores retirem suas ofertas.`,
    },
    {
      name: "DHCPACK",
      from: "server",
      src: `${config.server}:67`,
      dst: `${config.ip}:68 (ou broadcast)`,
      text: "O servidor confirma. O cliente configura a interface e pode testar conflito com ARP antes de usar o endereço.",
    },
  ];
}

/* ---------- LAB-08: DNS ---------- */

const zones = {
  "www.example.com": { A: "192.0.2.80", AAAA: "2001:db8::80", ttl: 300 },
  "mail.example.org": {
    A: "198.51.100.25",
    AAAA: "2001:db8:25::25",
    ttl: 3600,
  },
  "api.example.net": { A: "203.0.113.10", AAAA: "2001:db8:10::10", ttl: 60 },
};
export const dnsNames = Object.keys(zones);

/**
 * Resolution from the recursive resolver's point of view. `cache` maps
 * "name type" to { value, expires }, in simulated seconds (`now`).
 */
export function resolve(name, type, cache, now) {
  const zone = zones[name];
  if (!zone) throw new Error("Nome fora do exemplo.");
  const key = `${name} ${type}`;
  const cached = cache[key];
  const tld = name.split(".").pop();
  const domain = name.split(".").slice(-2).join(".");
  if (cached && cached.expires > now) {
    return {
      fromCache: true,
      cache,
      steps: [
        {
          from: "client",
          to: "resolver",
          text: `Consulta ${name} ${type} com recursão desejada (RD=1).`,
        },
        {
          from: "resolver",
          to: "client",
          text: `Resposta do cache: ${cached.value}, TTL restante ${cached.expires - now} s. Nenhum outro servidor foi consultado.`,
        },
      ],
      answer: cached.value,
      remaining: cached.expires - now,
    };
  }
  const tldCached = cache[`${tld} NS`]?.expires > now;
  const steps = [
    {
      from: "client",
      to: "resolver",
      text: `Consulta ${name} ${type} com recursão desejada (RD=1).`,
    },
  ];
  if (!tldCached)
    steps.push(
      {
        from: "resolver",
        to: "root",
        text: `Pergunta a um servidor raiz por ${name} ${type}.`,
      },
      {
        from: "root",
        to: "resolver",
        text: `Referência: a raiz indica os servidores do TLD .${tld}.`,
      },
    );
  else
    steps.push({
      from: "resolver",
      to: "resolver",
      text: `Os servidores de .${tld} já estão em cache; a raiz não é consultada.`,
    });
  steps.push(
    { from: "resolver", to: "tld", text: `Pergunta ao servidor de .${tld}.` },
    {
      from: "tld",
      to: "resolver",
      text: `Referência: o TLD indica os servidores autoritativos de ${domain}.`,
    },
    {
      from: "resolver",
      to: "auth",
      text: `Pergunta ao autoritativo de ${domain}.`,
    },
    {
      from: "auth",
      to: "resolver",
      text: `Resposta autoritativa (AA=1): ${zone[type]}, TTL ${zone.ttl} s.`,
    },
    {
      from: "resolver",
      to: "client",
      text: `O resolvedor responde ao cliente e guarda a resposta em cache por ${zone.ttl} s.`,
    },
  );
  return {
    fromCache: false,
    cache: {
      ...cache,
      [key]: { value: zone[type], expires: now + zone.ttl },
      [`${tld} NS`]: { value: `servidores de .${tld}`, expires: now + 172800 },
    },
    steps,
    answer: zone[type],
    remaining: zone.ttl,
  };
}

/* ---------- LAB-11: HTTP ---------- */

export const httpScenarios = {
  200: { reason: "OK", text: "O recurso existe e foi entregue." },
  301: {
    reason: "Moved Permanently",
    text: "O recurso mudou de endereço para sempre; o cliente deve usar a URL em Location daqui em diante.",
  },
  400: {
    reason: "Bad Request",
    text: "A requisição está malformada (por exemplo, JSON inválido) e o servidor não pode processá-la.",
  },
  401: {
    reason: "Unauthorized",
    text: "Falta autenticação válida. O cabeçalho WWW-Authenticate indica o esquema esperado.",
  },
  403: {
    reason: "Forbidden",
    text: "O servidor sabe quem você é (ou não precisa saber) e recusa o acesso ao recurso.",
  },
  404: {
    reason: "Not Found",
    text: "Não há recurso nesse caminho, ou o servidor prefere não revelar que existe.",
  },
  500: {
    reason: "Internal Server Error",
    text: "Erro inesperado no servidor ao processar a requisição.",
  },
  503: {
    reason: "Service Unavailable",
    text: "O servidor está sobrecarregado ou em manutenção; Retry-After pode indicar quando tentar de novo.",
  },
};

export function httpExchange({ method, path, status }) {
  if (!/^\/[A-Za-z0-9._~\-/]*$/.test(path))
    throw new Error("Use um caminho que comece com / e sem espaços.");
  const body = ["POST", "PUT"].includes(method) ? '{"nome":"exemplo"}' : null;
  const request = [
    `${method} ${path} HTTP/1.1`,
    "Host: www.example.com",
    "User-Agent: navegador-didatico/1.0",
    "Accept: text/html,application/json",
    ...(body
      ? ["Content-Type: application/json", `Content-Length: ${body.length}`]
      : []),
    "",
    ...(body ? [body] : []),
  ].join("\n");
  const scenario = httpScenarios[status];
  const headers = [
    `HTTP/1.1 ${status} ${scenario.reason}`,
    "Date: Thu, 24 Dec 2026 12:00:00 GMT",
    "Server: exemplo",
  ];
  let responseBody = "";
  if (status === 200) {
    if (method === "HEAD")
      headers.push(
        "Content-Type: text/html; charset=utf-8",
        "Content-Length: 1256",
      );
    else {
      responseBody =
        method === "GET" ? "<!doctype html> … (página)" : '{"status":"ok"}';
      headers.push(
        `Content-Type: ${method === "GET" ? "text/html" : "application/json"}; charset=utf-8`,
      );
    }
  }
  if (status === 301) headers.push(`Location: https://www.example.com${path}`);
  if (status === 401) headers.push('WWW-Authenticate: Bearer realm="exemplo"');
  if (status === 503) headers.push("Retry-After: 120");
  if (status >= 400) {
    headers.push("Content-Type: text/plain; charset=utf-8");
    responseBody = method === "HEAD" ? "" : `${status} ${scenario.reason}`;
  }
  const response = [
    ...headers,
    "",
    ...(responseBody ? [responseBody] : []),
  ].join("\n");
  const safe = ["GET", "HEAD", "OPTIONS"].includes(method);
  const idempotent = safe || ["PUT", "DELETE"].includes(method);
  return {
    request,
    response,
    scenario,
    safe,
    idempotent,
    headOmitsBody: method === "HEAD",
  };
}

/* ---------- LAB-12: TLS ---------- */

export const tlsScenarios = {
  valid: { label: "Certificado válido", fail: null },
  expired: {
    label: "Certificado expirado",
    fail: "O período de validade (notAfter) já passou.",
  },
  name: {
    label: "Nome diferente",
    fail: "O certificado foi emitido para outro nome; não cobre www.example.com.",
  },
  unknown: {
    label: "Emissor desconhecido",
    fail: "A cadeia não leva a uma autoridade certificadora confiável no cliente (por exemplo, autoassinado).",
  },
};

export function tlsSteps(scenario) {
  const steps = [
    {
      from: "client",
      label: "ClientHello",
      text: "Versões suportadas (TLS 1.3), suítes de cifra, um valor aleatório, uma parte do acordo de chaves (key_share) e o nome pedido (SNI: www.example.com).",
    },
    {
      from: "server",
      label: "ServerHello",
      text: "Suíte escolhida e o key_share do servidor. Os dois lados combinam os key_shares (Diffie-Hellman efêmero) e derivam as chaves do handshake.",
    },
    {
      from: "server",
      label: "{EncryptedExtensions}",
      text: "A partir daqui, tudo vai cifrado com as chaves do handshake.",
    },
    {
      from: "server",
      label: "{Certificate}",
      text: "Cadeia de certificados: certificado do servidor e intermediários.",
    },
    {
      from: "server",
      label: "{CertificateVerify}",
      text: "Assinatura com a chave privada do certificado sobre o handshake: prova que o servidor tem essa chave.",
    },
    {
      from: "server",
      label: "{Finished}",
      text: "MAC sobre todo o handshake: detecta qualquer alteração nas mensagens.",
    },
  ];
  const failure = tlsScenarios[scenario].fail;
  steps.push({
    from: "client",
    label: "Validação do certificado",
    text: failure
      ? `Falha: ${failure} O cliente envia um alerta TLS e aborta; nenhum dado da aplicação é trocado.`
      : "O cliente confere a cadeia até uma autoridade confiável, o nome (www.example.com), as datas e a assinatura. Tudo confere.",
    failed: Boolean(failure),
  });
  if (!failure)
    steps.push(
      {
        from: "client",
        label: "{Finished}",
        text: "O cliente confirma o handshake. Ambos derivam as chaves de tráfego.",
      },
      {
        from: "both",
        label: "[Dados da aplicação]",
        text: "Dados cifrados e autenticados (AEAD) nos dois sentidos: confidencialidade e integridade.",
      },
    );
  return steps;
}
