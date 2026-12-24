---
acronym: SNMP
name: Simple Network Management Protocol
category: application
kind: Protocolo da camada de aplicação para gerência de dispositivos de rede
layer: Aplicação (7)
purpose: Consultar e alterar variáveis de gerência (MIB) de equipamentos e receber notificações deles.
transport: UDP
ports: 161 (UDP) para consultas ao agente e 162 (UDP) para notificações, por convenção
related: [udp, ntp]
refs: [rfc3411, rfc3414]
labs: [performance]
tools: [monitoring]
articles:
  [
    application/gerencia-e-tempo,
    performance/disponibilidade-e-qos,
    security/seguranca-de-protocolos,
  ]
keywords:
  [
    snmp,
    gerência,
    mib,
    oid,
    agente,
    gerente,
    trap,
    inform,
    community,
    snmpv3,
    porta 161,
    porta 162,
  ]
---

## Funcionamento

Um gerente consulta agentes instalados em roteadores, switches e servidores. Cada informação — contadores de interface, uso de CPU, nome do equipamento — é uma variável identificada por um OID na MIB. O gerente lê valores periodicamente e calcula taxas pela diferença entre amostras; o agente envia notificações quando algo relevante acontece, como uma interface que caiu.

## Tipos de mensagens

| PDU                                          | Função                      |
| -------------------------------------------- | --------------------------- |
| GetRequest / GetNextRequest / GetBulkRequest | Ler uma ou várias variáveis |
| SetRequest                                   | Alterar uma variável        |
| Response                                     | Resposta do agente          |
| SNMPv2-Trap                                  | Notificação sem confirmação |
| InformRequest                                | Notificação com confirmação |

## Exemplo de comunicação

```text
gerente 192.0.2.5 -> agente 192.0.2.1:161   GetRequest  ifHCInOctets.2
agente -> gerente                           Response    ifHCInOctets.2 = 918273645
agente 192.0.2.1 -> gerente 192.0.2.5:162   SNMPv2-Trap linkDown ifIndex 3
```

## Características de segurança

As versões 1 e 2c usam uma "community" que trafega em claro e funciona como senha compartilhada. Prefira SNMPv3 com autenticação e privacidade (modelo USM), conceda acesso somente leitura quando possível e restrinja quem pode consultar os agentes. O NetAtlas não usa SNMP: seu monitoramento lê contadores das interfaces locais do próprio servidor.
