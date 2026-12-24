---
title: Latência e perda
summary: Ping ICMP com latência mínima, média e máxima, jitter e perda para um destino autorizado.
order: 15
tool: latency
keywords: [latência, ping, rtt, jitter, perda, icmp, echo, atraso]
articles: [performance/atrasos, performance/jitter-e-perda, network/icmp]
labs: [performance, real-icmp, real-latency]
tools: [diagnostics, monitoring]
---

## Para que serve

Envia uma pequena série de mensagens ICMP Echo Request e mede o tempo de ida e volta (RTT) das respostas.

## Passo a passo

1. Informe o **IP de destino autorizado**.
2. Ajuste o **Timeout (segundos)**.
3. Marque a confirmação de autorização e clique em **Executar diagnóstico**.

## Como interpretar

| Métrica             | Significado                                                          |
| ------------------- | -------------------------------------------------------------------- |
| Latência mínima     | Melhor caso observado; aproxima o atraso de propagação e transmissão |
| Latência média      | Atraso típico nas amostras                                           |
| Latência máxima     | Pior caso; picos indicam filas                                       |
| Jitter              | Variação entre amostras consecutivas                                 |
| Perda de pacotes    | Percentual de pedidos sem resposta                                   |
| Respostas recebidas | Quantas respostas chegaram                                           |

Uma diferença grande entre mínima e máxima sugere filas no caminho. Perda pequena pode ser limitação de taxa de ICMP nos roteadores, e não perda do tráfego real.

## Limitações

Muitos hosts e firewalls bloqueiam ICMP. Sem respostas, a conclusão correta é "não houve resposta ICMP", não "o destino está desligado". Para acompanhar ao longo do tempo, cadastre o destino no [Monitoramento](#monitoring).
