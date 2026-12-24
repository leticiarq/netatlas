/**
 * Message sequences for the sequence diagrams. A step whose `from` equals
 * `to` is a local action (drawn as a note). Addresses use documentation
 * ranges (RFC 5737, RFC 9542).
 */
export const sequences = {
  arp: {
    title: "Resolução ARP na mesma rede",
    source: "RFC 826",
    participants: [
      ["a", "Host A 192.0.2.10"],
      ["others", "Outros hosts da LAN"],
      ["b", "Host B 192.0.2.20"],
    ],
    steps: [
      {
        from: "a",
        to: "a",
        label: "Consulta a tabela ARP",
        detail:
          "A quer enviar um pacote para 192.0.2.20, que está na mesma sub-rede, mas não tem o MAC correspondente na tabela ARP.",
      },
      {
        from: "a",
        to: "b",
        broadcast: true,
        label: "ARP Request (broadcast)",
        detail:
          'Quadro com destino ff:ff:ff:ff:ff:ff: "Quem tem 192.0.2.20? Responda para 192.0.2.10". O switch entrega o broadcast a todas as portas da VLAN.',
      },
      {
        from: "others",
        to: "others",
        label: "Descartam o pedido",
        detail:
          "Os demais hosts recebem o broadcast, veem que o IP pedido não é deles e não respondem.",
      },
      {
        from: "b",
        to: "a",
        label: "ARP Reply (unicast)",
        detail:
          'B responde diretamente a A: "192.0.2.20 está em 00:00:5e:00:53:02". B também pode aprender o par IP–MAC de A.',
      },
      {
        from: "a",
        to: "a",
        label: "Atualiza a tabela ARP",
        detail:
          "A guarda 192.0.2.20 → 00:00:5e:00:53:02 por um tempo limitado (a entrada expira).",
      },
      {
        from: "a",
        to: "b",
        label: "Quadro com o pacote IP",
        detail:
          "Agora A monta o quadro Ethernet com o MAC de B como destino e envia o pacote IP.",
      },
    ],
  },
  dhcp: {
    title: "Concessão DHCP (DORA)",
    source: "RFC 2131",
    participants: [
      ["client", "Cliente (porta UDP 68)"],
      ["server", "Servidor DHCP (porta UDP 67)"],
    ],
    steps: [
      {
        from: "client",
        to: "server",
        broadcast: true,
        label: "DHCPDISCOVER",
        detail:
          "O cliente ainda não tem IP: envia de 0.0.0.0 para o broadcast 255.255.255.255, procurando servidores.",
      },
      {
        from: "server",
        to: "client",
        label: "DHCPOFFER",
        detail:
          "O servidor oferece um endereço (por exemplo 192.0.2.50) e parâmetros como máscara, gateway, DNS e tempo de concessão.",
      },
      {
        from: "client",
        to: "server",
        broadcast: true,
        label: "DHCPREQUEST",
        detail:
          "O cliente aceita uma oferta. A mensagem ainda é broadcast para que outros servidores saibam que sua oferta foi recusada.",
      },
      {
        from: "server",
        to: "client",
        label: "DHCPACK",
        detail:
          "O servidor confirma a concessão. O cliente configura a interface e pode verificar conflito com ARP antes de usar o endereço.",
      },
      {
        from: "client",
        to: "client",
        label: "Renovação em T1",
        detail:
          "Por padrão, em 50% do tempo de concessão (T1) o cliente pede renovação diretamente ao servidor, com DHCPREQUEST unicast.",
      },
    ],
  },
  dns: {
    title: "Resolução DNS iterativa a partir de um resolvedor recursivo",
    source: "RFC 1034 e RFC 1035",
    participants: [
      ["client", "Cliente (stub)"],
      ["resolver", "Resolvedor recursivo"],
      ["root", "Servidor raiz"],
      ["tld", "Servidor TLD .com"],
      ["auth", "Autoritativo example.com"],
    ],
    steps: [
      {
        from: "client",
        to: "resolver",
        label: "www.example.com A? (RD=1)",
        detail:
          'O sistema operacional pergunta ao resolvedor configurado e pede recursão: "resolva por mim".',
      },
      {
        from: "resolver",
        to: "root",
        label: "www.example.com A?",
        detail:
          "Sem a resposta em cache, o resolvedor começa pela raiz (cujos endereços ele conhece de antemão).",
      },
      {
        from: "root",
        to: "resolver",
        label: "Referência: NS de .com",
        detail:
          "A raiz não sabe a resposta, mas indica os servidores do TLD .com.",
      },
      {
        from: "resolver",
        to: "tld",
        label: "www.example.com A?",
        detail: "O resolvedor repete a pergunta ao servidor do TLD.",
      },
      {
        from: "tld",
        to: "resolver",
        label: "Referência: NS de example.com",
        detail: "O TLD indica os servidores autoritativos da zona example.com.",
      },
      {
        from: "resolver",
        to: "auth",
        label: "www.example.com A?",
        detail: "O resolvedor pergunta ao servidor autoritativo.",
      },
      {
        from: "auth",
        to: "resolver",
        label: "A 192.0.2.80, TTL 300 (AA=1)",
        detail: "Resposta autoritativa com o registro e seu TTL.",
      },
      {
        from: "resolver",
        to: "client",
        label: "A 192.0.2.80 (RA=1)",
        detail:
          "O resolvedor responde ao cliente e guarda as respostas em cache pelo TTL. Uma consulta igual nos próximos 300 s é respondida sem ir à raiz.",
      },
    ],
  },
  tcp: {
    title: "Conexão TCP: abertura, dados e encerramento",
    source: "RFC 9293",
    participants: [
      ["client", "Cliente 192.0.2.10:49152"],
      ["server", "Servidor 198.51.100.20:443"],
    ],
    steps: [
      {
        from: "client",
        to: "server",
        label: "SYN seq=1000",
        detail:
          "O cliente escolhe um número de sequência inicial (ISN) e pede a abertura. Estado do cliente: SYN-SENT.",
      },
      {
        from: "server",
        to: "client",
        label: "SYN-ACK seq=5000 ack=1001",
        detail:
          "O servidor aceita, envia seu próprio ISN e confirma o SYN do cliente (o SYN consome um número). Estado: SYN-RECEIVED.",
      },
      {
        from: "client",
        to: "server",
        label: "ACK seq=1001 ack=5001",
        detail:
          "O cliente confirma o SYN do servidor. Os dois lados passam a ESTABLISHED.",
      },
      {
        from: "client",
        to: "server",
        label: "Dados seq=1001 (100 bytes)",
        detail: "O cliente envia 100 bytes, numerados de 1001 a 1100.",
      },
      {
        from: "server",
        to: "client",
        label: "ACK ack=1101",
        detail:
          "O servidor confirma que recebeu tudo até o byte 1100 e espera o 1101.",
      },
      {
        from: "client",
        to: "server",
        label: "FIN seq=1101",
        detail: "O cliente não tem mais dados. Estado: FIN-WAIT-1.",
      },
      {
        from: "server",
        to: "client",
        label: "ACK ack=1102",
        detail:
          "O servidor confirma o FIN (CLOSE-WAIT). O cliente vai a FIN-WAIT-2; o servidor ainda pode enviar dados.",
      },
      {
        from: "server",
        to: "client",
        label: "FIN seq=5001",
        detail: "O servidor também encerra o seu sentido. Estado: LAST-ACK.",
      },
      {
        from: "client",
        to: "server",
        label: "ACK ack=5002",
        detail:
          "O cliente confirma e entra em TIME-WAIT por um tempo antes de liberar a conexão; o servidor vai a CLOSED.",
      },
    ],
  },
  http: {
    title: "Troca HTTP/1.1 em uma conexão persistente",
    source: "RFC 9110 e RFC 9112",
    participants: [
      ["client", "Navegador"],
      ["server", "Servidor web"],
    ],
    steps: [
      {
        from: "client",
        to: "server",
        label: "Conexão TCP (e TLS, se HTTPS)",
        detail:
          "Antes do HTTP/1.1, é preciso resolver o nome (DNS) e abrir a conexão TCP; em HTTPS, também o handshake TLS.",
      },
      {
        from: "client",
        to: "server",
        label: "GET /index.html",
        detail:
          "Requisição com método, caminho, versão e cabeçalhos como Host e Accept.",
      },
      {
        from: "server",
        to: "client",
        label: "200 OK + HTML",
        detail:
          "Resposta com código de status, cabeçalhos (Content-Type, Cache-Control, ETag) e corpo.",
      },
      {
        from: "client",
        to: "server",
        label: "GET /logo.png (If-None-Match)",
        detail:
          "Na mesma conexão, o navegador pede um recurso que já tem em cache, enviando o ETag guardado.",
      },
      {
        from: "server",
        to: "client",
        label: "304 Not Modified",
        detail:
          "O recurso não mudou: o servidor responde sem corpo e o navegador usa a cópia em cache.",
      },
    ],
  },
  tls: {
    title: "Handshake TLS 1.3 (completo, sem retomada)",
    source: "RFC 9846, que substituiu a RFC 8446",
    participants: [
      ["client", "Cliente"],
      ["server", "Servidor"],
    ],
    steps: [
      {
        from: "client",
        to: "server",
        label: "ClientHello",
        detail:
          "Versões e suítes suportadas, um valor aleatório, uma parte do acordo de chaves (key_share) e o nome do servidor (SNI).",
      },
      {
        from: "server",
        to: "client",
        label: "ServerHello",
        detail:
          "Suíte escolhida e o key_share do servidor. A partir daqui os dois lados derivam as chaves do handshake; o restante vai cifrado.",
      },
      {
        from: "server",
        to: "client",
        label: "{EncryptedExtensions}",
        detail:
          "Parâmetros adicionais, como o protocolo de aplicação negociado (ALPN).",
      },
      {
        from: "server",
        to: "client",
        label: "{Certificate}",
        detail: "Cadeia de certificados do servidor.",
      },
      {
        from: "server",
        to: "client",
        label: "{CertificateVerify}",
        detail:
          "Assinatura sobre o handshake com a chave privada do certificado: prova que o servidor possui essa chave.",
      },
      {
        from: "server",
        to: "client",
        label: "{Finished}",
        detail:
          "Código de autenticação sobre todo o handshake, que detecta alterações nas mensagens.",
      },
      {
        from: "client",
        to: "client",
        label: "Valida o certificado",
        detail:
          "O cliente verifica a cadeia até uma autoridade confiável, o nome pedido, o período de validade e a assinatura. Se falhar, a conexão é abortada.",
      },
      {
        from: "client",
        to: "server",
        label: "{Finished}",
        detail:
          "O cliente confirma o handshake. Os dois lados derivam as chaves de tráfego da aplicação.",
      },
      {
        from: "client",
        to: "server",
        label: "[Dados da aplicação]",
        detail:
          "Dados (por exemplo, HTTP) cifrados e autenticados com AEAD, nos dois sentidos.",
      },
    ],
  },
};

export const sequenceIds = new Set(Object.keys(sequences));
