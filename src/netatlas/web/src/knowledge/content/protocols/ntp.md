---
acronym: NTP
name: Network Time Protocol
category: application
kind: Protocolo da camada de aplicação para sincronização de relógios
layer: Aplicação (7)
purpose: Manter os relógios dos sistemas sincronizados com fontes de referência, compensando o atraso da rede.
transport: UDP
ports: 123 (UDP), por convenção
related: [udp, snmp, tls]
refs: [rfc5905]
labs: [performance]
tools: [settings]
articles:
  [
    application/gerencia-e-tempo,
    security/certificados-e-pki,
    performance/atrasos,
  ]
keywords:
  [ntp, tempo, relógio, sincronização, stratum, offset, atraso, porta 123]
---

## Funcionamento

Os servidores se organizam em estratos: o estrato 1 está ligado diretamente a uma referência, como GPS ou relógio atômico; cada nível abaixo sincroniza com o anterior. Cada troca registra quatro marcas de tempo — envio do cliente (T1), chegada ao servidor (T2), saída do servidor (T3) e chegada ao cliente (T4) — e o cliente calcula o deslocamento do relógio e o atraso de ida e volta, ajustando o relógio aos poucos.

## Tipos de mensagens e cálculos

| Elemento                | Significado                 |
| ----------------------- | --------------------------- |
| Modo cliente / servidor | Consulta e resposta         |
| Stratum                 | Distância até a referência  |
| Deslocamento (offset)   | ((T2 − T1) + (T3 − T4)) / 2 |
| Atraso (delay)          | (T4 − T1) − (T3 − T2)       |

## Exemplo de comunicação

```text
T1 = 10,000 s  cliente envia
T2 = 10,060 s  servidor recebe
T3 = 10,061 s  servidor responde
T4 = 10,041 s  cliente recebe
offset = ((10,060 − 10,000) + (10,061 − 10,041)) / 2 = 0,040 s
delay  = (10,041 − 10,000) − (10,061 − 10,060)     = 0,040 s
```

O relógio do cliente está 40 ms atrasado em relação ao servidor; o atraso de ida e volta é 40 ms.

## Características de segurança

Relógios errados quebram a validação de certificados, a correlação de registros e a autenticação baseada em tempo. Use várias fontes confiáveis, limite consultas de terceiros ao seu servidor e desative recursos de monitoramento que já foram usados em ataques de amplificação. Existe uma extensão de segurança (NTS) para autenticar as respostas.
