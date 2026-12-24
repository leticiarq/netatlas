---
title: Disponibilidade, redundância e qualidade de serviço
summary: Como medir e aumentar a disponibilidade de serviços de rede, o significado dos "noves", redundância, e como QoS prioriza tráfego quando há congestionamento.
order: 4
level: Intermediário
keywords:
  [
    disponibilidade,
    availability,
    uptime,
    sla,
    noves,
    mtbf,
    mttr,
    redundância,
    redundancy,
    alta disponibilidade,
    qos,
    quality of service,
    qualidade de serviço,
    diffserv,
    dscp,
    priorização,
    fila,
    prioridade,
    congestionamento,
  ]
protocols: [ipv4, tcp]
labs: [performance]
tools: [monitoring, alerts, dashboard]
refs: [rfc2474, rfc2475, kurose, nist-800-41]
---

## Disponibilidade

**Disponibilidade** é a fração do tempo em que um serviço funciona como esperado. É também um dos três pilares da segurança da informação (confidencialidade, integridade e disponibilidade).

```text
disponibilidade = tempo funcionando / tempo total
```

| Disponibilidade | Indisponibilidade máxima por ano | Por mês (30 dias)    |
| --------------- | -------------------------------- | -------------------- |
| 99%             | cerca de 3,65 dias               | cerca de 7,2 horas   |
| 99,9%           | cerca de 8,8 horas               | cerca de 43 minutos  |
| 99,99%          | cerca de 53 minutos              | cerca de 4,3 minutos |
| 99,999%         | cerca de 5,3 minutos             | cerca de 26 segundos |

Contratos de nível de serviço (SLA) costumam ser expressos nesses "noves".

### MTBF e MTTR

- **MTBF:** tempo médio entre falhas.
- **MTTR:** tempo médio para reparar.

```text
disponibilidade ≈ MTBF / (MTBF + MTTR)
```

Reduzir o tempo de reparo (bom monitoramento, peças de reposição, procedimentos documentados) aumenta a disponibilidade tanto quanto reduzir falhas.

## Componentes em série e em paralelo

- **Em série** (todos precisam funcionar): as disponibilidades se multiplicam. Roteador 99,9% × enlace 99,5% × servidor 99,9% ≈ 99,3%.
- **Em paralelo** (basta um funcionar): a indisponibilidade se multiplica. Dois enlaces de 99,5%: 1 − (0,005 × 0,005) = 99,9975%.

É por isso que **redundância** — dois enlaces de operadoras diferentes, dois roteadores, servidores replicados — é a principal ferramenta de alta disponibilidade. Redundância só ajuda se as falhas forem **independentes**: dois enlaces no mesmo duto podem ser cortados pela mesma escavação.

## Medindo disponibilidade com cuidado

Medições por sondagem (ping, conexão TCP, requisição HTTP a intervalos) estimam a disponibilidade **observada**, não a real:

- Uma sondagem que falha por problema no caminho do monitor não significa serviço indisponível para os usuários.
- Sondagens inconclusivas (tempo esgotado por filtro) não devem contar como falha confirmada.
- Intervalos longos entre sondagens não veem quedas curtas.

## Qualidade de serviço (QoS)

Na comutação de pacotes, todos disputam as mesmas filas. **QoS** é o conjunto de mecanismos para tratar tráfegos de forma diferente quando há congestionamento.

| Mecanismo                   | O que faz                                                                     |
| --------------------------- | ----------------------------------------------------------------------------- |
| Classificação e marcação    | Identifica o tipo de tráfego e marca o pacote (DSCP no IP, PCP na tag 802.1Q) |
| Filas com prioridade        | Tráfego de voz é transmitido antes do restante                                |
| Escalonamento ponderado     | Cada classe recebe uma fração garantida do enlace                             |
| Policiamento e modelagem    | Limita a taxa de uma classe, descartando ou atrasando o excedente             |
| Gerenciamento ativo de fila | Descarta ou marca cedo para evitar filas longas                               |

O modelo **DiffServ** (RFC 2475) é o mais usado: os pacotes recebem uma marca na borda da rede, e cada roteador aplica um tratamento por classe, sem manter estado por fluxo.

### Limites do QoS

- QoS **redistribui** a capacidade; não a cria. Se o enlace estiver sempre saturado, alguém sofrerá.
- Marcas DSCP geralmente não são respeitadas entre redes de administrações diferentes, inclusive na Internet pública.
- O efeito só existe onde há fila: priorizar num enlace ocioso não muda nada.

::: lab performance

## Relação com cibersegurança

Ataques de negação de serviço atacam a disponibilidade. Defesas combinam capacidade extra, filtragem na borda ou no provedor, limitação de taxa e redundância geográfica. Monitorar disponibilidade e definir alertas permite reagir rapidamente.

## Aplicação no NetAtlas

**Monitoramento** executa ciclos sob demanda que testam destinos e serviços configurados e calcula a disponibilidade observada, separando amostras inconclusivas. **Alertas** mostra condições abertas pelas políticas, e o **Painel** resume a disponibilidade por verificação.

## Perguntas de revisão

Q: Quanto tempo de indisponibilidade por ano permite um SLA de 99,9%?
A: Cerca de 8,8 horas.

Q: Dois servidores independentes de 99% em paralelo atingem que disponibilidade?
A: 1 − 0,01 × 0,01 = 99,99%.

Q: QoS aumenta a capacidade de um enlace congestionado?
A: Não. Ele decide quem é atendido primeiro; a capacidade total continua a mesma.
