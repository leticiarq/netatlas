---
acronym: ICMP
name: Internet Control Message Protocol
category: network
kind: Protocolo auxiliar da camada de rede para erros e diagnóstico no IPv4
layer: Rede (3)
purpose: Informar erros de entrega (destino inalcançável, TTL esgotado, MTU excedida) e oferecer diagnósticos como o ping.
transport: Encapsulado diretamente em IPv4 (número de protocolo 1)
ports: Não usa portas (mensagens identificadas por tipo e código)
header: icmp
related: [ipv4, icmpv6, udp]
refs: [rfc792, rfc1122, rfc1191]
labs: [ttl, real-icmp, real-latency]
tools: [latency, routes, diagnostics]
articles:
  [
    network/icmp,
    network/ttl-e-traceroute,
    network/mtu-e-fragmentacao,
    performance/jitter-e-perda,
  ]
keywords:
  [
    icmp,
    ping,
    echo,
    echo request,
    echo reply,
    time exceeded,
    destination unreachable,
    tipo,
    código,
  ]
---

## Funcionamento

Roteadores e hosts geram mensagens ICMP quando algo impede a entrega de um datagrama, incluindo no corpo o início do datagrama problemático para que a origem identifique o fluxo afetado. Mensagens de consulta, como Echo Request e Echo Reply, servem ao diagnóstico. Não há mensagens ICMP sobre erros de mensagens ICMP de erro, para evitar cascatas.

## Tipos de mensagens

| Tipo | Código | Mensagem                   | Uso                                                                          |
| ---- | ------ | -------------------------- | ---------------------------------------------------------------------------- |
| 0    | 0      | Echo Reply                 | Resposta do ping                                                             |
| 3    | 0–15   | Destination Unreachable    | Rede, host, porta inalcançável; proibido; fragmentação necessária (código 4) |
| 5    | 0–3    | Redirect                   | Indicação de rota melhor                                                     |
| 8    | 0      | Echo Request               | Ping                                                                         |
| 11   | 0      | Time Exceeded (TTL)        | Base do traceroute                                                           |
| 11   | 1      | Time Exceeded (remontagem) | Fragmentos não chegaram a tempo                                              |

## Exemplo de comunicação

```text
192.0.2.10   -> 198.51.100.20  Echo Request  id=0x1a2b seq=1
198.51.100.20 -> 192.0.2.10    Echo Reply    id=0x1a2b seq=1   RTT 23,4 ms
```

## Características de segurança

O ICMP é frequentemente filtrado ou limitado em taxa; por isso a ausência de resposta é inconclusiva e não prova que um host está desligado. Bloquear todo ICMP quebra a descoberta de Path MTU. Recomenda-se permitir mensagens de erro essenciais, limitar a taxa de Echo e ignorar Redirects em hosts.
