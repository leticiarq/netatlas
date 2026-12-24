/**
 * Deterministic local search: case and accent insensitive, word-prefix
 * matching, Portuguese/English synonym expansion and field-weighted ranking.
 * No network, no persistence and no learned model.
 */

export function normalize(text) {
  return String(text ?? "")
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
}

export function words(text) {
  return normalize(text)
    .split(/[^a-z0-9]+/)
    .filter(Boolean);
}

/* Each group lists equivalent terms in Portuguese and English. */
export const synonymGroups = [
  ["roteamento", "routing"],
  ["roteador", "router", "roteadores", "routers"],
  ["comutador", "switch", "switches"],
  ["enlace", "link", "data link"],
  ["quadro", "frame", "quadros", "frames"],
  ["pacote", "packet", "pacotes", "packets"],
  ["segmento", "segment"],
  ["datagrama", "datagram"],
  ["camada", "layer", "camadas", "layers"],
  ["endereco", "address", "enderecamento", "addressing"],
  ["mascara", "mask", "netmask"],
  ["sub rede", "subrede", "subnet", "subnetting", "sub redes"],
  ["largura de banda", "bandwidth", "banda"],
  ["vazao", "throughput"],
  ["latencia", "latency"],
  ["atraso", "delay", "retardo"],
  ["perda", "loss"],
  ["sem fio", "wireless", "wi fi", "wifi", "wlan"],
  ["seguranca", "security"],
  ["criptografia", "cryptography", "encryption", "cifra"],
  ["certificado", "certificate"],
  ["porta", "port", "portas", "ports"],
  ["conexao", "connection"],
  ["handshake", "aperto de mao", "negociacao"],
  ["fisica", "physical"],
  ["sinal", "signal", "sinais", "signals"],
  ["ruido", "noise"],
  ["cabecalho", "header", "cabecalhos", "headers"],
  ["carga util", "payload"],
  ["nuvem", "cloud"],
  ["balanceamento de carga", "load balancing", "balanceador"],
  ["resolucao de nomes", "name resolution", "resolver", "resolvedor"],
  ["encaminhamento", "forwarding"],
  ["tabela de roteamento", "routing table"],
  ["vizinhanca", "neighbor", "neighbour", "vizinho"],
  ["difusao", "broadcast"],
  ["controle de fluxo", "flow control"],
  ["congestionamento", "congestion"],
  ["janela", "window"],
  ["confirmacao", "acknowledgment", "acknowledgement", "ack"],
  ["sequencia", "sequence"],
  ["fragmentacao", "fragmentation"],
  ["topologia", "topology"],
  ["estrela", "star"],
  ["anel", "ring"],
  ["malha", "mesh"],
  ["barramento", "bus"],
  ["arvore", "tree"],
  ["dispositivo", "device", "equipamento", "equipment"],
  ["servidor", "server"],
  ["cliente", "client"],
  ["correio", "email", "e mail", "mail"],
  ["transferencia de arquivos", "file transfer"],
  ["tempo de vida", "time to live", "ttl", "hop limit"],
  ["descoberta", "discovery"],
  ["captura", "capture", "sniffing"],
  ["desempenho", "performance"],
  ["disponibilidade", "availability"],
  ["integridade", "integrity"],
  ["confidencialidade", "confidentiality"],
  ["autenticacao", "authentication"],
  ["chave", "key", "chaves", "keys"],
  ["funcao hash", "hashing", "hash", "resumo criptografico"],
  ["deteccao de erros", "error detection"],
  ["multiplexacao", "multiplexing"],
  ["codificacao", "encoding"],
  ["modulacao", "modulation"],
  ["fibra optica", "optical fiber", "fiber", "fibra"],
  ["par trancado", "twisted pair"],
  ["coaxial", "coax"],
  ["frequencia", "frequency"],
  ["canal", "channel", "canais", "channels"],
  ["conteiner", "container", "containers", "conteineres"],
  ["virtualizacao", "virtualization"],
  ["microsservicos", "microservices", "microsservico"],
  ["proxy reverso", "reverse proxy"],
  ["ponto de acesso", "access point", "ap"],
  ["fila", "queue", "enfileiramento", "queuing"],
  ["gargalo", "bottleneck"],
  ["entrega confiavel", "reliable delivery", "confiabilidade", "reliability"],
  ["retransmissao", "retransmission"],
  ["soma de verificacao", "checksum"],
  ["varredura", "scan", "scanning"],
  ["ataque", "attack"],
  ["negacao de servico", "denial of service", "dos", "ddos"],
  ["homem no meio", "man in the middle", "mitm"],
  ["falsificacao", "spoofing"],
];

const synonymIndex = new Map();
for (const group of synonymGroups) {
  const normalized = group.map(normalize);
  for (const term of normalized) synonymIndex.set(term, normalized);
}

/** Alternatives for one query word, including multi-word equivalents. */
export function alternatives(term) {
  const t = normalize(term);
  return [...new Set([t, ...(synonymIndex.get(t) || [])])];
}

/**
 * Builds a reusable index. Each document needs `id` and `fields`, a map of
 * field name to text; `weights` gives the score of a hit in each field.
 */
export function createIndex(documents, weights) {
  return documents.map((doc) => ({
    doc,
    fields: Object.entries(doc.fields).map(([name, text]) => {
      const values = (Array.isArray(text) ? text : [text]).map((v) =>
        words(v).join(" "),
      );
      return {
        weight: weights[name] ?? 1,
        exact: new Set(values.filter(Boolean)),
        haystack: ` ${values.join(" ")} `,
      };
    }),
  }));
}

function bestField(fields, alts) {
  let best = 0;
  for (const field of fields) {
    for (const alt of alts) {
      const phrase = words(alt).join(" ");
      if (!phrase) continue;
      if (field.exact.has(phrase)) best = Math.max(best, field.weight * 2);
      else if (field.haystack.includes(` ${phrase}`))
        best = Math.max(best, field.weight);
    }
  }
  return best;
}

/**
 * Every query word (or one of its synonyms) must start a word somewhere in
 * the document. Results are sorted by score, then by title.
 */
export function search(index, query, limit = 50) {
  const terms = words(query);
  if (!terms.length) return [];
  const phraseAlts = alternatives(words(query).join(" "));
  const results = [];
  for (const entry of index) {
    let score = 0;
    let all = true;
    for (const term of terms) {
      const hit = bestField(entry.fields, alternatives(term));
      if (!hit) {
        all = false;
        break;
      }
      score += hit;
    }
    if (!all && terms.length > 1) {
      const phrase = bestField(entry.fields, phraseAlts);
      if (phrase) {
        all = true;
        score = phrase * terms.length;
      }
    }
    if (all) results.push({ ...entry.doc, score });
  }
  results.sort(
    (a, b) =>
      b.score - a.score ||
      String(a.title).localeCompare(String(b.title), "pt-BR"),
  );
  return results.slice(0, limit);
}
