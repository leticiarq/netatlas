---
title: A internet está lenta
summary: Como separar atraso, perda, saturação local e lentidão de um serviço específico usando medições reais.
order: 101
keywords:
  [
    internet lenta,
    lentidão,
    devagar,
    latência alta,
    velocidade,
    banda,
    perda,
    congestionamento,
  ]
articles:
  [
    performance/atrasos,
    performance/jitter-e-perda,
    performance/largura-de-banda-e-throughput,
    transport/controle-de-fluxo-e-congestionamento,
  ]
labs: [performance, real-latency]
tools: [latency, monitoring, dashboard, routes]
---

## Sintoma

Páginas demoram a abrir, chamadas travam ou downloads ficam abaixo do esperado.

## Hipóteses

- Enlace local saturado (alguém usando toda a banda).
- Filas em algum ponto do caminho, que aumentam o atraso e o jitter.
- Perda de pacotes, que faz o TCP reduzir a taxa de envio.
- Problema em um serviço específico, e não na rede.
- Sinal Wi-Fi fraco ou interferência.

## Passo a passo no NetAtlas

1. Em [Latência e perda](#latency), meça um destino próximo e autorizado, como o gateway da rede local. Anote mínima, média, máxima e perda.
2. Repita para um destino autorizado mais distante. Se só o distante piora, o problema está além da rede local.
3. Em [Monitoramento](#monitoring), cadastre a interface local e execute um ciclo; no [Painel](#dashboard), veja a utilização. Utilização perto de 100% indica saturação local.
4. Em [Rotas](#routes), verifique em que salto o atraso passa a crescer — e se ele se mantém nos saltos seguintes.
5. Se apenas um site é lento, siga o guia [Um site não funciona](#help/troubleshooting/site-nao-funciona).

## Como interpretar

Mínima baixa com média e máxima altas indica filas: a rede funciona, mas está congestionada em algum momento. Perda constante, mesmo pequena, derruba a vazão do TCP. Um único salto lento no traceroute que não afeta os seguintes geralmente é só o roteador respondendo ICMP com baixa prioridade.

## Limites da conclusão

Os testes medem o caminho até destinos autorizados, não até todos os serviços. Ping não mede largura de banda disponível.
