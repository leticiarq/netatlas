---
title: Monitoramento
summary: Ciclos sob demanda que verificam destinos, serviços e interfaces cadastrados e aplicam políticas de alerta.
order: 18
tool: monitoring
keywords:
  [
    monitoramento,
    ciclo,
    disponibilidade,
    política,
    alerta,
    limite,
    baseline,
    interfaces,
    utilização,
    retenção,
  ]
articles:
  [
    performance/disponibilidade-e-qos,
    performance/largura-de-banda-e-throughput,
    application/gerencia-e-tempo,
  ]
labs: [performance, real-interfaces]
tools: [alerts, dashboard, history]
---

## Para que serve

Executa um ciclo de verificações com uma configuração salva: ICMP e serviços nos destinos cadastrados e leitura das interfaces locais escolhidas. Não há coleta automática nem tarefas em segundo plano: cada ciclo começa por um clique.

## Configurar (Verificações e políticas)

1. Em **Destinos autorizados**, informe até 4 IPs e até 4 serviços no total. Para cada destino, marque se o ICMP deve ser verificado.
2. Para cada serviço, escolha o **Protocolo** (TCP, TLS ou UDP DNS), a **Porta** e a **Política**: "Esperar disponibilidade" ou, em TCP, "Esperar recusa TCP (fechado)". Em TLS, escolha o **TLS mínimo**.
3. Informe até 2 **Interfaces locais**, o timeout por serviço, a retenção em dias e o máximo de amostras.
4. Ajuste as **Políticas de alerta**: limite de RTT, de perda, de utilização, de expiração TLS, fator sobre a baseline de RTT e quantas amostras consecutivas confirmam um alerta.
5. Clique em **Salvar configuração inicial**. Salvar não inicia coleta.

## Executar

Em **Nova verificação**, marque a confirmação de autorização e clique em **Executar ciclo de monitoramento**. Ao terminar, use **Atualizar relatório**.

## Como interpretar

- **Disponibilidade observada** mostra, por destino e método, o percentual de amostras com resposta, quantas foram conclusivas e quantas foram inconclusivas.
- Para interfaces, o ciclo registra estado, velocidade nominal, taxas RX e TX em bits por segundo e utilização.
- **Limitações do último relatório** lista o que não pôde ser medido.

## Limitações

As taxas RX e TX são medidas numa janela curta, de cerca de 0,2 s, durante o ciclo: representam aquele instante, não uma média do período. Há um intervalo mínimo de 5 s após cada ciclo. Contadores de erro das interfaces não são exibidos.
