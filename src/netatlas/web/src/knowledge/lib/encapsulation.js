/**
 * Didactic model of encapsulation for LAB-02. Sizes follow the real minimum
 * headers: TCP 20 bytes, UDP 8, IPv4 20, Ethernet II 14 + FCS 4, with padding
 * to the 46-byte minimum payload. Addresses are documentation values.
 */
export const MAX_MESSAGE_BYTES = 1400;

export function utf8Length(text) {
  return new TextEncoder().encode(text).length;
}

export function hexPreview(text, limit = 16) {
  const bytes = [...new TextEncoder().encode(text)];
  const shown = bytes
    .slice(0, limit)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join(" ");
  return bytes.length > limit ? `${shown} …` : shown;
}

export function bitsPreview(text, limit = 4) {
  return [...new TextEncoder().encode(text)]
    .slice(0, limit)
    .map((b) => b.toString(2).padStart(8, "0"))
    .join(" ");
}

export function encapsulate(message, transport = "tcp") {
  const data = utf8Length(message);
  if (data < 1) throw new Error("Digite ao menos um caractere.");
  if (data > MAX_MESSAGE_BYTES)
    throw new Error(
      `Mensagem com ${data} bytes; use até ${MAX_MESSAGE_BYTES} para caber em um único quadro.`,
    );
  const tcp = transport === "tcp";
  const l4Header = tcp ? 20 : 8;
  const segment = data + l4Header;
  const packet = segment + 20;
  const padding = Math.max(0, 46 - packet);
  const frame = 14 + packet + padding + 4;
  const transportHeader = tcp
    ? {
        key: "tcp",
        name: "Cabeçalho TCP",
        size: 20,
        fields: [
          ["Porta de origem", "49152", "Porta efêmera do processo cliente."],
          [
            "Porta de destino",
            "8080",
            "Identifica o processo servidor (valor fictício).",
          ],
          [
            "Número de sequência",
            "1001",
            "Posição do primeiro byte destes dados no fluxo.",
          ],
          [
            "Número de confirmação",
            "5001",
            "Próximo byte esperado do outro lado.",
          ],
          ["Flags", "ACK, PSH", "Segmento de dados em uma conexão já aberta."],
          [
            "Janela",
            "64240",
            "Espaço livre no buffer do receptor (controle de fluxo).",
          ],
        ],
        role: "Permite entregar os dados ao processo certo (portas), em ordem e com confirmação.",
      }
    : {
        key: "udp",
        name: "Cabeçalho UDP",
        size: 8,
        fields: [
          ["Porta de origem", "53000", "Porta do processo remetente."],
          [
            "Porta de destino",
            "5353",
            "Porta do processo destino (valor fictício).",
          ],
          [
            "Comprimento",
            String(segment),
            "Cabeçalho UDP (8 bytes) mais os dados.",
          ],
          ["Checksum", "calculado", "Detecta erros; não há retransmissão."],
        ],
        role: "Entrega o datagrama ao processo certo (portas), sem conexão, ordem ou confirmação.",
      };
  const ipHeader = {
    key: "ipv4",
    name: "Cabeçalho IPv4",
    size: 20,
    fields: [
      ["Versão / IHL", "4 / 5", "IPv4 com cabeçalho de 20 bytes."],
      ["Comprimento total", String(packet), "Cabeçalho IP mais o segmento."],
      ["TTL", "64", "Decrementado por cada roteador do caminho."],
      [
        "Protocolo",
        tcp ? "6 (TCP)" : "17 (UDP)",
        "Diz ao destino qual transporte está dentro.",
      ],
      ["Origem", "192.0.2.10", "Endereço IP do remetente."],
      ["Destino", "198.51.100.20", "Endereço IP do destinatário final."],
    ],
    role: "Endereça o pacote de host a host, atravessando roteadores.",
  };
  const ethernetHeader = {
    key: "ethernet",
    name: "Cabeçalho Ethernet",
    size: 14,
    fields: [
      [
        "MAC de destino",
        "00:00:5e:00:53:01",
        "Próximo nó no enlace (por exemplo, o gateway), não o destino final.",
      ],
      [
        "MAC de origem",
        "00:00:5e:00:53:0a",
        "Interface que transmite o quadro.",
      ],
      ["EtherType", "0x0800", "Indica que o payload é IPv4."],
    ],
    role: "Leva o quadro até o próximo nó do mesmo enlace.",
  };
  const trailer = {
    key: "fcs",
    name: "FCS (CRC-32)",
    size: 4,
    fields: [
      [
        "FCS",
        "calculado",
        "Permite ao receptor detectar erros e descartar o quadro.",
      ],
    ],
    role: "Detecção de erros no quadro.",
  };
  const unit = tcp ? "Segmento TCP" : "Datagrama UDP";
  return {
    data,
    segment,
    packet,
    padding,
    frame,
    bits: (frame + 8) * 8,
    steps: [
      {
        layer: "Aplicação",
        unit: "Dados (mensagem)",
        size: data,
        parts: [{ key: "data", name: "Dados", size: data }],
        explain: `A aplicação entrega ${data} bytes de dados ao transporte por meio de um socket.`,
        receive:
          "O processo de destino lê os dados do socket, exatamente como foram enviados.",
      },
      {
        layer: "Transporte",
        unit,
        size: segment,
        header: transportHeader,
        parts: [
          { ...transportHeader },
          { key: "data", name: "Dados", size: data },
        ],
        explain: `O ${tcp ? "TCP" : "UDP"} acrescenta ${l4Header} bytes de cabeçalho: ${segment} bytes no total.`,
        receive: tcp
          ? "O TCP confere o checksum, ordena pelos números de sequência, confirma com ACK e entrega os dados ao processo da porta de destino."
          : "O UDP confere o checksum e entrega o datagrama ao processo da porta de destino; se ninguém escuta, o datagrama é descartado.",
      },
      {
        layer: "Rede",
        unit: "Pacote IPv4",
        size: packet,
        header: ipHeader,
        parts: [{ ...ipHeader }, { key: "segment", name: unit, size: segment }],
        explain: `O IP acrescenta 20 bytes: o pacote tem ${packet} bytes.`,
        receive:
          "O destino confere se o endereço é seu, lê o campo Protocolo e passa o conteúdo ao transporte indicado.",
      },
      {
        layer: "Enlace",
        unit: "Quadro Ethernet",
        size: frame,
        header: ethernetHeader,
        parts: [
          { ...ethernetHeader },
          { key: "packet", name: "Pacote IPv4", size: packet },
          ...(padding
            ? [{ key: "padding", name: "Preenchimento", size: padding }]
            : []),
          { ...trailer },
        ],
        explain: `O Ethernet acrescenta 14 bytes de cabeçalho e 4 de FCS${
          padding
            ? `, mais ${padding} de preenchimento para o mínimo de 46 bytes de payload`
            : ""
        }: ${frame} bytes.`,
        receive:
          "A placa de rede confere o FCS e o MAC de destino, lê o EtherType e entrega o pacote ao IPv4.",
      },
      {
        layer: "Física",
        unit: "Bits",
        size: frame + 8,
        parts: [
          { key: "preamble", name: "Preâmbulo + SFD", size: 8 },
          { key: "frame", name: "Quadro", size: frame },
        ],
        explain: `O quadro, precedido de 8 bytes de preâmbulo e SFD, vira ${(frame + 8) * 8} bits transmitidos como sinais no meio.`,
        receive:
          "O receptor sincroniza pelo preâmbulo, converte os sinais de volta em bits e reconstrói o quadro.",
      },
    ],
  };
}
