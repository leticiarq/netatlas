---
acronym: OSPF
name: Open Shortest Path First
category: network
kind: Protocolo de roteamento interior por estado de enlace
layer: Rede (3), transportado diretamente sobre IP
purpose: Calcular as melhores rotas dentro de um sistema autônomo a partir de um mapa completo da topologia.
transport: Diretamente sobre IP (número de protocolo 89), sem TCP nem UDP
ports: Não usa portas (é identificado pelo número de protocolo IP 89)
related: [ipv4, ipv6, rip, bgp]
refs: [rfc2328, rfc5340]
labs: [routing]
tools: [routes]
articles: [network/protocolos-de-roteamento, network/roteamento]
keywords:
  [
    ospf,
    estado de enlace,
    link state,
    dijkstra,
    lsa,
    área,
    backbone,
    hello,
    vizinhança,
    custo,
    roteamento dinâmico,
  ]
---

## Funcionamento

Os roteadores descobrem vizinhos com mensagens Hello e trocam anúncios de estado de enlace (LSAs) que descrevem seus enlaces e custos. Todos os roteadores de uma área montam o mesmo banco de dados e executam o algoritmo de Dijkstra para obter a árvore de caminhos mais curtos. Redes grandes são divididas em áreas ligadas à área 0 (backbone), o que limita o volume de anúncios. O OSPFv2 atende IPv4; o OSPFv3, IPv6.

## Tipos de mensagens

| Tipo | Nome                      | Função                      |
| ---- | ------------------------- | --------------------------- |
| 1    | Hello                     | Descobrir e manter vizinhos |
| 2    | Database Description      | Resumir o banco de dados    |
| 3    | Link State Request        | Pedir LSAs faltantes        |
| 4    | Link State Update         | Enviar LSAs                 |
| 5    | Link State Acknowledgment | Confirmar recebimento       |

## Exemplo de comunicação

```text
R1 -> 224.0.0.5 (IP proto 89)   Hello  área 0
R2 -> 224.0.0.5                 Hello  vê R1
R1 <-> R2                       Database Description / LS Request / LS Update / LS Ack
R1, R2                          Dijkstra: 203.0.113.0/24 via R2, custo 20
```

## Características de segurança

LSAs forjados podem desviar ou interromper o tráfego de toda a área. Use autenticação de mensagens, interfaces passivas onde não há vizinhos legítimos e filtragem do protocolo 89 nas bordas.
