---
acronym: ICMPv6
name: Internet Control Message Protocol para IPv6
category: network
kind: Protocolo auxiliar da camada de rede do IPv6, indispensável ao funcionamento da rede
layer: Rede (3)
purpose: Informar erros e diagnósticos no IPv6 e transportar o NDP (vizinhos, roteadores, autoconfiguração) e a gestão de grupos multicast.
transport: Encapsulado em IPv6 (Next Header 58)
ports: Não usa portas (mensagens identificadas por tipo e código)
related: [ipv6, ndp, icmp]
refs: [rfc4443, rfc4861, rfc8201]
labs: [ttl, real-icmp]
tools: [latency, routes]
articles: [network/icmp, network/ipv6, data-link/arp-e-ndp]
keywords:
  [
    icmpv6,
    ipv6,
    packet too big,
    echo,
    ndp,
    router advertisement,
    neighbor solicitation,
    mld,
  ]
---

## Funcionamento

O ICMPv6 mantém as funções do ICMP — erros e ping — e acrescenta outras essenciais: a descoberta de vizinhos e roteadores (NDP) e o gerenciamento de grupos multicast. Como roteadores IPv6 não fragmentam, a mensagem Packet Too Big é a única forma de a origem descobrir a MTU do caminho.

## Tipos de mensagens

| Tipo      | Mensagem                | Categoria             |
| --------- | ----------------------- | --------------------- |
| 1         | Destination Unreachable | Erro                  |
| 2         | Packet Too Big          | Erro (base do PMTUD)  |
| 3         | Time Exceeded           | Erro (Hop Limit)      |
| 4         | Parameter Problem       | Erro                  |
| 128 / 129 | Echo Request / Reply    | Diagnóstico           |
| 133 a 137 | Mensagens do NDP        | Vizinhos e roteadores |

## Exemplo de comunicação

```text
2001:db8::10 -> 2001:db8:20::80   Echo Request seq=1
2001:db8:20::80 -> 2001:db8::10   Echo Reply   seq=1
roteador -> 2001:db8::10          Packet Too Big  MTU=1400
```

## Características de segurança

Bloquear ICMPv6 indiscriminadamente quebra o IPv6: sem NDP não há resolução de vizinhos nem autoconfiguração, e sem Packet Too Big as conexões travam. A recomendação é filtrar seletivamente, permitindo os tipos essenciais e protegendo contra anúncios de roteador falsos com RA Guard.
