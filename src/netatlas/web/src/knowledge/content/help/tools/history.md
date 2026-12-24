---
title: Histórico
summary: Diagnósticos, cálculos, análises de pacotes e amostras de monitoramento persistidos no banco SQLite do servidor.
order: 20
tool: history
keywords:
  [histórico, registros, diagnósticos, amostras, sqlite, persistência, retenção]
articles: [performance/disponibilidade-e-qos]
labs: [real-latency]
tools: [monitoring, diagnostics]
---

## Para que serve

Consulta os resultados guardados pelo servidor, para comparar execuções e acompanhar mudanças ao longo do tempo.

## O que aparece

- **Histórico de diagnósticos**: cada diagnóstico, cálculo de sub-rede e análise de pacotes, com data, tipo, destino e resumo.
- **Amostras do monitoramento**: uma linha por ciclo retido, com destinos e interfaces. **Consultar amostra** abre os dados completos.

## Passo a passo

1. Navegue pelas páginas com os controles de paginação de cada tabela.
2. Abra os detalhes de uma linha para ver o resultado completo.
3. Compare execuções do mesmo destino em horários diferentes antes de tirar conclusões.

## Limitações

A quantidade de amostras guardadas depende da retenção configurada no Monitoramento e no servidor. Registros antigos podem ser removidos automaticamente pela retenção.
