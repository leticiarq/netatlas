---
title: Perda de pacotes
summary: Como medir a perda, localizar onde ela começa e diferenciar perda real de limitação de respostas ICMP.
order: 112
keywords:
  [
    perda de pacotes,
    packet loss,
    pacotes perdidos,
    falhas intermitentes,
    ping perde,
  ]
articles:
  [
    performance/jitter-e-perda,
    transport/entrega-confiavel,
    wireless/sinal-e-interferencia,
    data-link/deteccao-de-erros,
  ]
labs: [performance, real-latency]
tools: [latency, routes, monitoring]
---

## Sintoma

Chamadas cortam, conexões caem ou o ping mostra pedidos sem resposta.

## Hipóteses

- Congestionamento: filas cheias descartam pacotes.
- Problema físico: cabo, conector ou interferência no Wi-Fi.
- Roteadores limitando a taxa de respostas ICMP (perda só aparente).

## Passo a passo no NetAtlas

1. Em [Latência e perda](#latency), meça o gateway local e depois um destino distante, ambos autorizados.
2. Se o gateway já perde pacotes, o problema está na rede local: verifique cabos, sinal Wi-Fi e a utilização no [Monitoramento](#monitoring).
3. Se só o destino distante perde, use [Rotas](#routes) para ver a partir de qual salto os tempos pioram.
4. Execute ciclos de monitoramento em horários diferentes para ver se a perda acompanha os horários de maior uso.

## Como interpretar

Perda que aparece em um salto intermediário, mas não no destino final, normalmente é limitação de ICMP naquele roteador. Perda real aparece no destino e se mantém nos saltos seguintes. Perda que cresce nos horários de pico sugere congestionamento; perda constante sugere problema físico.
