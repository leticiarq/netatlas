---
title: Controle de acesso ao meio — CSMA/CD e CSMA/CA
summary: Como vários transmissores compartilham um meio, protocolos de partição, de acesso aleatório e de revezamento, o contexto histórico do CSMA/CD e por que o Wi-Fi usa CSMA/CA.
order: 4
level: Intermediário
keywords:
  [
    mac,
    controle de acesso ao meio,
    medium access control,
    csma,
    csma/cd,
    csma/ca,
    colisão,
    collision,
    backoff,
    recuo exponencial,
    aloha,
    tdma,
    half-duplex,
    full-duplex,
    rts,
    cts,
    terminal oculto,
    hidden terminal,
  ]
protocols: [ethernet]
labs: [physical]
tools: [monitoring]
refs: [kurose, ieee-8023, ieee-80211, bonaventure]
---

## O problema

Quando vários nós compartilham o mesmo meio — um cabo coaxial antigo, o ar de uma rede Wi-Fi —, duas transmissões simultâneas se misturam e nenhuma é entendida: uma **colisão**. Um **protocolo de acesso ao meio** define quem pode transmitir e quando.

## Três famílias

| Família           | Ideia                                                 | Exemplos                              |
| ----------------- | ----------------------------------------------------- | ------------------------------------- |
| Partição do canal | Dividir o meio em fatias fixas de tempo ou frequência | TDMA, FDMA                            |
| Acesso aleatório  | Transmitir quando quiser e tratar colisões            | ALOHA, CSMA/CD, CSMA/CA               |
| Revezamento       | Passar a vez de forma organizada                      | Sondagem (polling), passagem de token |

Partições fixas desperdiçam capacidade quando poucos nós transmitem; acesso aleatório é eficiente com pouca carga e sofre com muita; revezamento tem sobrecarga de coordenação.

## CSMA: escutar antes de falar

**CSMA** (Carrier Sense Multiple Access): antes de transmitir, o nó escuta o meio; se estiver ocupado, espera. Ainda assim colisões acontecem, porque o sinal leva tempo para se propagar: dois nós podem achar o meio livre ao mesmo tempo.

## CSMA/CD — contexto histórico

O **CSMA/CD** (Collision Detection) foi o método da Ethernet original, em cabo coaxial compartilhado e depois com hubs:

1. Escuta o meio; se livre, transmite.
2. Enquanto transmite, compara o que envia com o que ouve. Se detectar colisão, interrompe e envia um sinal de reforço (jam).
3. Espera um tempo aleatório (**recuo exponencial binário**): após a n-ésima colisão, escolhe um número entre 0 e 2ⁿ − 1 de intervalos, até um limite.
4. Tenta de novo.

Para que uma colisão fosse detectada enquanto o quadro ainda era transmitido, o quadro precisava de um **tamanho mínimo** (64 bytes) e a rede, de um tamanho máximo.

**Hoje**, com switches e enlaces full-duplex, cada porta tem um enlace dedicado nos dois sentidos: **não existem colisões** e o CSMA/CD não atua. Ele continua no padrão para compatibilidade com half-duplex e como conceito fundamental, mas é raro vê-lo operar em redes atuais.

## CSMA/CA — o caso sem fio

No rádio, detectar colisões enquanto se transmite é impraticável: o próprio sinal abafa o dos outros, e um nó pode não ouvir outro que o ponto de acesso ouve (**terminal oculto**). O Wi-Fi usa **CSMA/CA** (Collision Avoidance):

1. Escuta o meio por um intervalo; se livre, ainda espera um **tempo aleatório** (backoff) antes de transmitir, contando só enquanto o meio estiver livre.
2. Transmite o quadro inteiro.
3. O receptor responde com um **ACK**. Sem ACK, o emissor supõe colisão ou erro, aumenta a janela de backoff e retransmite.
4. Opcionalmente, reserva o meio com **RTS/CTS**: o emissor pede (RTS), o AP autoriza (CTS), e todos que ouvem o CTS — inclusive terminais ocultos — aguardam.

## Comparação

|                       | CSMA/CD                                       | CSMA/CA                                                  |
| --------------------- | --------------------------------------------- | -------------------------------------------------------- |
| Meio                  | Cabo compartilhado (half-duplex)              | Rádio                                                    |
| Colisão               | Detectada durante a transmissão               | Evitada com espera aleatória; inferida pela falta de ACK |
| Confirmação no enlace | Não                                           | Sim (ACK)                                                |
| Situação atual        | Praticamente inativo com switches full-duplex | Em uso em todo Wi-Fi                                     |

## Simplex, half e full-duplex

O modo de duplex de um enlace determina se há disputa: em **full-duplex**, cada sentido tem seu canal e não há colisões. Um **descasamento de duplex** (um lado em full, outro em half) é uma causa clássica de lentidão e erros em portas Ethernet. Ver [Multiplexação e duplex](#learning/physical/multiplexacao-e-duplex).

## Relação com cibersegurança

Um transmissor que ignora as regras de acesso (interferência proposital no rádio) pode impedir que outros transmitam — uma negação de serviço física. Em Wi-Fi, quadros de gerência falsificados também já foram usados para desconectar clientes; o WPA3 exige proteção desses quadros.

## Aplicação no NetAtlas

**Monitoramento** registra, para as interfaces locais configuradas, o estado, a velocidade nominal do enlace e as taxas de recepção e transmissão. Uma interface cabeada que negocia velocidade abaixo do esperado ou entrega muito menos do que deveria sugere problema físico ou de duplex — confirme com os contadores de erro do sistema operacional.

## Perguntas de revisão

Q: Por que o CSMA/CD praticamente não atua em redes Ethernet atuais?
A: Porque switches com enlaces full-duplex eliminam o meio compartilhado e, com ele, as colisões.

Q: Por que o Wi-Fi não usa detecção de colisão?
A: Porque um rádio não consegue ouvir outros transmissores enquanto transmite e pode nem ouvir terminais ocultos.

Q: O que o recuo exponencial binário faz após repetidas colisões?
A: Aumenta o intervalo de onde o tempo de espera aleatório é sorteado, reduzindo a chance de novas colisões.
