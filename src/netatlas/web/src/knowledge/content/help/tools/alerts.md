---
title: Alertas
summary: Condições abertas pelas políticas do monitoramento e eventos observados, como novos dispositivos.
order: 21
tool: alerts
keywords: [alertas, eventos, políticas, limites, novo dispositivo, condição]
articles: [security/ids-ips-e-monitoramento, performance/disponibilidade-e-qos]
labs: [performance]
tools: [monitoring, devices]
---

## Para que serve

Mostra o que ultrapassou um limite definido nas políticas do [Monitoramento](#monitoring) e os eventos registrados pelo servidor.

## O que aparece

- **Alertas ativos de políticas**: condição (por exemplo, RTT acima do limite ou certificado perto de expirar), recurso afetado e última observação.
- **Eventos e novos dispositivos**: mudanças observadas; **Consultar evento** mostra os detalhes.

## Passo a passo

1. Use **Configurar políticas** para ajustar os limites no Monitoramento.
2. Execute um ciclo. Um alerta só é aberto depois do número de amostras consecutivas definido na política.
3. Volte a esta página para ver o que foi aberto.

## Como interpretar

Um alerta descreve uma condição medida, não uma causa. Um dispositivo novo ou uma mudança de associação não confirma ataque: verifique com o guia [Encontrar um dispositivo desconhecido](#help/troubleshooting/dispositivo-desconhecido).
