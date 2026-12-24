---
acronym: UDP
name: User Datagram Protocol
category: transport
kind: Protocolo da camada de transporte sem conexão
layer: Transporte (4)
purpose: Entregar datagramas a processos identificados por portas, com verificação de erros e sem garantias de entrega ou ordem.
transport: É o próprio protocolo de transporte; é carregado diretamente pelo IP (número de protocolo 17)
ports: Define portas de 16 bits (0 a 65535); serviços usam portas convencionais, como 53 para DNS e 123 para NTP
header: udp
related: [tcp, quic, dns, dhcp, ntp, snmp]
refs: [rfc768, rfc1071, rfc9000]
labs: [tcp-udp, dns]
tools: [services, routes, packets]
articles:
  [transport/udp, transport/tcp-vs-udp, transport/servicos-de-transporte]
keywords:
  [
    udp,
    user datagram protocol,
    datagrama,
    sem conexão,
    checksum,
    porta,
    tempo real,
  ]
---

## Funcionamento

O UDP acrescenta ao IP portas de origem e destino, um campo de comprimento e um checksum. Cada datagrama é independente: não há estabelecimento de conexão, confirmação, retransmissão, ordenação nem controle de congestionamento. A aplicação decide como lidar com perdas e com o ritmo de envio.

## Tipos de mensagens

O UDP tem um único tipo de mensagem, o datagrama. O significado de cada datagrama é dado pelo protocolo de aplicação que o usa (consulta DNS, mensagem DHCP, pacote QUIC, amostra de voz).

| Uso típico                      | Porta convencional |
| ------------------------------- | ------------------ |
| DNS                             | 53                 |
| DHCP (servidor / cliente)       | 67 / 68            |
| NTP                             | 123                |
| SNMP (consultas / notificações) | 161 / 162          |
| QUIC (HTTP/3)                   | 443                |

## Exemplo de comunicação

```text
192.0.2.10:53001 -> 198.51.100.53:53   consulta DNS  www.example.com A
198.51.100.53:53 -> 192.0.2.10:53001   resposta DNS  192.0.2.80
```

Se a consulta ou a resposta se perder, o cliente DNS reenvia após um tempo limite.

## Características de segurança

Sem handshake, o endereço de origem é facilmente forjado, o que permite ataques de reflexão e amplificação contra serviços que respondem com mensagens maiores do que a consulta. Testar portas UDP é ambíguo: a ausência de resposta não distingue porta aberta, filtrada ou perda.
