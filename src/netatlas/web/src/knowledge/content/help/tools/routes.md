---
title: Rotas
summary: Traceroute UDP com limite de saltos até um destino autorizado, para observar o caminho dos pacotes.
order: 13
tool: routes
keywords:
  [rotas, traceroute, tracert, saltos, ttl, caminho, roteadores, time exceeded]
articles: [network/ttl-e-traceroute, network/roteamento, network/icmp]
labs: [ttl, routing, real-traceroute]
tools: [diagnostics, latency]
---

## Para que serve

Mostra os roteadores entre o servidor e um destino. O NetAtlas envia datagramas UDP com TTL crescente; cada roteador que descarta um pacote por TTL esgotado responde com ICMP Time Exceeded, revelando um salto.

## Passo a passo

1. Informe o **IP de destino autorizado** (endereço literal IPv4 ou IPv6).
2. Ajuste **Máximo de saltos** (1 a 16) e **Timeout (segundos)** (até 3 s por salto).
3. Marque a confirmação de autorização e clique em **Executar diagnóstico**.
4. Leia a lista de saltos e a interpretação abaixo do resultado.

## Como interpretar

- Um salto sem resposta (`*`) costuma ser um roteador que não envia ICMP ou um filtro no caminho; o tráfego normal pode continuar passando.
- O tempo de cada salto inclui o processamento da resposta ICMP pelo roteador, que costuma ter baixa prioridade: um salto intermediário lento não indica, sozinho, gargalo.
- O caminho de volta pode ser diferente do de ida, e o caminho pode mudar entre execuções.

## Limitações

O limite de saltos é pequeno de propósito. Destinos fora das redes autorizadas são recusados pelo servidor.
