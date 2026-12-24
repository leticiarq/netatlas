---
acronym: RIP
name: Routing Information Protocol
category: network
kind: Protocolo de roteamento interior por vetor de distância
layer: Rede (3), com mensagens transportadas em UDP
purpose: Trocar rotas entre roteadores de uma rede pequena usando a quantidade de saltos como métrica.
transport: UDP
ports: 520 (UDP) para RIPv2; 521 (UDP) para RIPng, por convenção
related: [udp, ipv4, ipv6, ospf, bgp]
refs: [rfc2453, rfc2080]
labs: [routing]
tools: [routes]
articles: [network/protocolos-de-roteamento, network/roteamento]
keywords:
  [
    rip,
    ripv2,
    ripng,
    vetor de distância,
    saltos,
    bellman-ford,
    contagem ao infinito,
    split horizon,
    roteamento dinâmico,
  ]
---

## Funcionamento

Cada roteador envia periodicamente (a cada 30 s) sua tabela aos vizinhos. Ao receber, soma 1 à distância de cada rota e adota a melhor. A métrica máxima é 15 saltos; 16 significa inalcançável, o que limita o tamanho da rede. Para reduzir laços e a contagem ao infinito, usa split horizon, poison reverse e atualizações disparadas.

## Tipos de mensagens

| Mensagem | Função                                                    |
| -------- | --------------------------------------------------------- |
| Request  | Pedir a tabela do vizinho (por exemplo, ao iniciar)       |
| Response | Anunciar rotas: prefixo, máscara, próximo salto e métrica |

## Exemplo de comunicação

```text
R1 -> 224.0.0.9:520   Response  198.51.100.0/24  métrica 1
R2 recebe e instala   198.51.100.0/24  via R1  métrica 2
R2 -> 224.0.0.9:520   Response  198.51.100.0/24  métrica 2
```

## Características de segurança

Um roteador falso pode anunciar rotas e desviar tráfego. O RIPv2 permite autenticação das mensagens; habilite-a, aceite atualizações apenas nas interfaces necessárias e prefira OSPF em redes maiores.
