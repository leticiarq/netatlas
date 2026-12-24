---
title: Ver o caminho dos pacotes
summary: Como usar o traceroute para identificar os roteadores entre o servidor e um destino e onde o caminho para.
order: 108
keywords: [caminho, rota, traceroute, saltos, onde para, roteador, ttl]
articles: [network/ttl-e-traceroute, network/roteamento, network/icmp]
labs: [ttl, routing, real-traceroute]
tools: [routes, latency]
---

## Situação

Você quer saber por quais roteadores o tráfego passa até um destino autorizado ou em que ponto ele deixa de avançar.

## Passo a passo no NetAtlas

1. Em [Rotas](#routes), informe o IP de destino e o máximo de saltos (até 16).
2. Execute e observe a lista de saltos e os tempos.
3. Repita algumas vezes: caminhos podem variar por balanceamento.
4. Compare com o ping em [Latência e perda](#latency) ao destino final.

## Como interpretar

- O primeiro salto costuma ser o gateway da rede local.
- Saltos com `*` não responderam ICMP Time Exceeded; se os seguintes aparecem, o tráfego passou por eles normalmente.
- Se todos os saltos após certo ponto ficam sem resposta, pode haver um filtro ou falta de rota ali — ou o destino apenas não responde ao UDP do traceroute.
- Endereços privados no meio do caminho são comuns dentro de provedores.
