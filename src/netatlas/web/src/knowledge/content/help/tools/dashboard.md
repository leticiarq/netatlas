---
title: Painel
summary: Resumo do último ciclo de monitoramento, dos diagnósticos recentes, dos dispositivos observados e das interfaces locais.
order: 10
tool: dashboard
keywords:
  [
    painel,
    dashboard,
    resumo,
    visão geral,
    interfaces,
    latência,
    jitter,
    perda,
    utilização,
  ]
articles:
  [
    performance/atrasos,
    performance/jitter-e-perda,
    performance/largura-de-banda-e-throughput,
  ]
labs: [performance]
tools: [monitoring, devices]
---

## Para que serve

O Painel reúne, numa só tela, o que já foi coletado por outras ferramentas. Ele não executa testes por conta própria: os números vêm do último ciclo de [Monitoramento](#monitoring), do histórico de diagnósticos e do inventário passivo de [Dispositivos](#devices).

## O que aparece

| Bloco                            | Origem dos dados                                             |
| -------------------------------- | ------------------------------------------------------------ |
| Latência média, Perda de pacotes | Primeiro destino com ICMP no último ciclo de monitoramento   |
| Jitter                           | Ping mais recente entre os diagnósticos salvos               |
| Taxa observada                   | Soma de RX e TX de uma interface monitorada                  |
| Latência nas amostras retidas    | RTT médio por ciclo retido                                   |
| Alertas abertos                  | Condições das políticas do monitor                           |
| Dispositivos encontrados         | Inventário passivo mais recente                              |
| Utilização das interfaces        | Maior direção RX/TX sobre a capacidade nominal               |
| Distribuição de protocolos       | Último PCAP analisado entre os 50 diagnósticos mais recentes |
| Disponibilidade por verificação  | Percentual de amostras com resposta                          |
| Interfaces locais                | Nome, estado, tipo e endereços IPv4 e IPv6 do servidor       |

## Passo a passo

1. Configure destinos e interfaces em [Monitoramento](#monitoring) e execute um ciclo.
2. Atualize o inventário em [Dispositivos](#devices).
3. Volte ao Painel: os blocos sem dados indicam qual ferramenta ainda não foi usada.

## Como interpretar

- "Disponibilidade por verificação" é o percentual de amostras com resposta, não o tempo em que o equipamento ficou ligado.
- Utilização é calculada sobre a velocidade nominal informada pela interface; ela não mede a capacidade real do caminho até a Internet.
- Um bloco vazio significa ausência de coleta, não ausência de problema.

## Limitações

O Painel mostra apenas o servidor onde a API roda e os destinos configurados. Ele não é atualizado em segundo plano: os dados mudam depois de um novo ciclo ou diagnóstico.
