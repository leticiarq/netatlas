---
title: Verificar se um serviço está disponível
summary: Como confirmar que um serviço responde agora e como acompanhar sua disponibilidade ao longo do tempo.
order: 106
keywords:
  [
    serviço disponível,
    porta aberta,
    uptime,
    disponibilidade,
    verificação,
    monitorar serviço,
  ]
articles: [transport/conexao-tcp, performance/disponibilidade-e-qos]
labs: [tcp-handshake, real-tcp]
tools: [services, monitoring, alerts]
---

## Sintoma

Você precisa confirmar que um serviço autorizado está atendendo e saber se ele fica fora do ar em certos horários.

## Passo a passo no NetAtlas

1. Em [Serviços e protocolos](#services), teste a porta com TCP. Para HTTP, HTTPS, TLS ou DNS, use o tipo correspondente para verificar também o protocolo.
2. Para acompanhar ao longo do tempo, cadastre o destino em [Monitoramento](#monitoring) com o protocolo, a porta e a política "Esperar disponibilidade".
3. Execute ciclos em horários diferentes e veja a **Disponibilidade observada**.
4. Ajuste as políticas de alerta e acompanhe em [Alertas](#alerts).

## Como interpretar

Handshake TCP concluído mostra que algum processo aceita conexões na porta — não que a aplicação esteja funcionando bem. Testes do protocolo (HTTP, TLS, DNS) dão mais evidência. A disponibilidade observada é o percentual de amostras com sucesso nos momentos medidos, não o tempo total em que o serviço ficou no ar.
