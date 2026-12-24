---
title: Gerência de rede e sincronização de tempo — SNMP e NTP
summary: Como equipamentos são monitorados com SNMP (MIB, OIDs, consultas e notificações) e por que relógios sincronizados por NTP são essenciais para logs, certificados e segurança.
order: 11
level: Intermediário
keywords:
  [
    snmp,
    mib,
    oid,
    community,
    trap,
    snmpv3,
    gerência,
    management,
    monitoramento,
    ntp,
    network time protocol,
    tempo,
    relógio,
    clock,
    stratum,
    offset,
    sincronização,
  ]
protocols: [snmp, ntp, udp]
labs: [tls]
tools: [monitoring, alerts]
refs: [rfc3411, rfc3414, rfc5905, kurose]
---

## Por que gerenciar

Redes com dezenas ou milhares de equipamentos não podem ser verificadas uma a uma. A **gerência de rede** reúne monitoramento (está funcionando?), desempenho (está sobrecarregado?), configuração, falhas e segurança. Dois protocolos de aplicação sustentam boa parte disso: **SNMP**, para consultar e receber eventos dos equipamentos, e **NTP**, para manter os relógios coerentes.

## SNMP

O **SNMP** (Simple Network Management Protocol) segue um modelo gerente-agente:

- **Agente:** software no equipamento (switch, roteador, impressora, servidor) que expõe informações.
- **Gerente:** sistema de monitoramento que consulta os agentes e recebe notificações.
- **MIB:** a estrutura das informações, organizada como uma árvore; cada item tem um **OID** (identificador de objeto), como `1.3.6.1.2.1.1.3.0` para o tempo desde a inicialização.

### Operações

| Operação                | Direção          | Uso                                        |
| ----------------------- | ---------------- | ------------------------------------------ |
| Get / GetNext / GetBulk | gerente → agente | Ler valores, percorrer tabelas             |
| Set                     | gerente → agente | Alterar configuração                       |
| Trap / Inform           | agente → gerente | Notificar eventos, como queda de interface |

Transporte: **UDP**, porta 161 no agente para consultas e porta 162 no gerente para notificações.

### Versões e segurança

| Versão       | Autenticação                              | Cifragem              |
| ------------ | ----------------------------------------- | --------------------- |
| SNMPv1 e v2c | "Community", uma senha em texto claro     | Não                   |
| SNMPv3       | Usuários com autenticação (USM, RFC 3414) | Opcional, recomendada |

Communities padrão como `public` e `private` ainda são encontradas em equipamentos mal configurados e permitem ler — às vezes alterar — a configuração. Use SNMPv3 com autenticação e cifragem, e restrinja quem pode consultar.

## NTP

O **NTP** (Network Time Protocol) sincroniza relógios pela rede, sobre **UDP na porta 123**. Os servidores formam uma hierarquia de **estratos**: estrato 1 está ligado diretamente a uma referência (GPS, relógio atômico); estrato 2 sincroniza com o 1; e assim por diante.

### Como estima o tempo

O cliente registra quatro instantes: envio (t1), chegada ao servidor (t2), saída do servidor (t3) e chegada de volta (t4). Com eles calcula:

```text
atraso  = (t4 − t1) − (t3 − t2)
offset  = ((t2 − t1) + (t3 − t4)) / 2
```

O offset é quanto o relógio local está adiantado ou atrasado. A estimativa supõe caminhos de ida e volta simétricos; assimetria gera erro.

## Por que o tempo importa

- **Logs:** correlacionar eventos de vários equipamentos numa investigação exige relógios coerentes.
- **Certificados TLS:** um relógio errado faz certificados válidos parecerem expirados ou ainda não válidos.
- **Autenticação:** protocolos como Kerberos e códigos de uso único baseados em tempo falham com relógios dessincronizados.
- **Medições:** latências calculadas com relógios diferentes ficam sem sentido.

## Relação com cibersegurança

- SNMP com community padrão é achado comum de auditoria.
- Servidores NTP mal configurados já foram usados para amplificar ataques de negação de serviço.
- Um atacante que altera o relógio de um host pode fazer certificados revogados ou expirados parecerem válidos.

## Aplicação no NetAtlas

**Monitoramento** executa ciclos sob demanda que medem disponibilidade, latência e taxas das interfaces locais, e **Alertas** mostra as condições abertas pelas políticas — o mesmo tipo de informação que um sistema de gerência obtém por SNMP. O NetAtlas não implementa consultas SNMP. Para entender o efeito do relógio em certificados, use o laboratório de TLS.

## Perguntas de revisão

Q: Quais portas o SNMP usa para consultas e para notificações?
A: UDP 161 no agente para consultas e UDP 162 no gerente para traps e informs.

Q: Por que SNMPv1 e v2c são considerados inseguros?
A: Porque autenticam com uma community em texto claro e não cifram os dados.

Q: Que efeito um relógio atrasado tem na verificação de certificados?
A: Um certificado recém-emitido pode parecer ainda não válido, e um expirado pode parecer válido.
