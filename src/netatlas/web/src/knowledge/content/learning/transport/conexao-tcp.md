---
title: Abertura e encerramento de conexões TCP
summary: O three-way handshake passo a passo, estados da conexão, encerramento com FIN, TIME-WAIT, RST e o que cada resultado de um teste de porta significa.
order: 4
level: Intermediário
keywords:
  [
    handshake,
    three-way handshake,
    aperto de mão,
    syn,
    syn-ack,
    ack,
    fin,
    rst,
    time-wait,
    estados,
    states,
    listen,
    established,
    close-wait,
    conexão,
    connection,
  ]
protocols: [tcp]
labs: [tcp-handshake, real-tcp]
tools: [services]
refs: [rfc9293, kurose, rfc4987, bonaventure]
---

## Por que um handshake

Antes de trocar dados, cliente e servidor precisam: confirmar que o outro existe e está disposto a conversar; combinar números de sequência iniciais; e trocar parâmetros como MSS e escala de janela. O **three-way handshake** faz isso com três segmentos.

## O three-way handshake

::: diagram sequence tcp

1. **SYN:** o cliente envia um segmento com a flag SYN e seu número de sequência inicial, por exemplo seq = x. Estado do cliente: SYN-SENT.
2. **SYN-ACK:** o servidor responde com SYN e ACK, seu próprio número inicial seq = y e ack = x + 1. Estado do servidor: SYN-RECEIVED.
3. **ACK:** o cliente confirma com ack = y + 1. Ambos passam a ESTABLISHED.

O SYN e o FIN **consomem um número de sequência**, mesmo sem carregar dados — por isso os ACKs são x + 1 e y + 1.

Por que três e não dois? Com duas mensagens, o servidor não saberia se o cliente recebeu seu número inicial, e um SYN antigo e atrasado na rede poderia criar uma conexão fantasma.

::: lab tcp-handshake

## Estados da conexão

| Estado                  | Significado                                                    |
| ----------------------- | -------------------------------------------------------------- |
| LISTEN                  | Servidor aguardando conexões numa porta                        |
| SYN-SENT                | Cliente enviou SYN e aguarda resposta                          |
| SYN-RECEIVED            | Servidor recebeu SYN e respondeu SYN-ACK                       |
| ESTABLISHED             | Conexão aberta; dados podem fluir                              |
| FIN-WAIT-1 / FIN-WAIT-2 | Quem fechou primeiro aguarda confirmação e o FIN do outro lado |
| CLOSE-WAIT              | Recebeu FIN; aguarda a aplicação local fechar                  |
| LAST-ACK                | Enviou o próprio FIN e aguarda a confirmação                   |
| TIME-WAIT               | Fechou; espera um tempo antes de liberar o par de portas       |
| CLOSED                  | Sem conexão                                                    |

## Encerramento

Cada sentido é fechado separadamente, porque a conexão é full-duplex:

1. Lado A envia **FIN** ("não tenho mais dados").
2. Lado B confirma com **ACK**; ainda pode enviar dados (meia conexão aberta).
3. Quando termina, B envia seu **FIN**.
4. A confirma com **ACK** e entra em **TIME-WAIT**.

O TIME-WAIT dura duas vezes o tempo máximo de vida de um segmento (2 × MSL). Ele garante que o último ACK possa ser reenviado se se perder e que segmentos atrasados da conexão antiga não sejam confundidos com uma nova conexão que use as mesmas portas.

## RST: o encerramento abrupto

Um segmento com **RST** encerra a conexão imediatamente, sem a troca de FINs. Acontece quando:

- chega um SYN para uma porta sem socket escutando (**porta fechada**);
- uma aplicação aborta a conexão;
- chega um segmento que não pertence a nenhuma conexão conhecida.

## Interpretando um teste de porta

| Resultado      | O que aconteceu     | O que se pode concluir                                |
| -------------- | ------------------- | ----------------------------------------------------- |
| Conectado      | SYN → SYN-ACK → ACK | Há um processo aceitando conexões na porta            |
| Recusado       | SYN → RST           | O host respondeu; nenhum processo escuta ali          |
| Tempo esgotado | SYN sem resposta    | Inconclusivo: filtro, perda, rota ou host inacessível |

Um tempo esgotado **não prova** que o host está desligado, e uma conexão aceita **não prova** que o serviço é vulnerável.

## Relação com cibersegurança

- **Inundação de SYN** explora o estado SYN-RECEIVED; **SYN cookies** permitem ao servidor não guardar estado até receber o ACK final.
- Muitas conexões em CLOSE-WAIT indicam aplicação que não fecha sockets — um defeito, não um ataque.
- Varreduras "meio abertas" enviam SYN e, ao receber SYN-ACK, respondem RST, sem completar a conexão.

## Aplicação no NetAtlas

O teste TCP de **Serviços e protocolos** executa exatamente esse handshake com uma porta autorizada e reporta conectado, recusado ou tempo esgotado, além do tempo de conexão — que corresponde aproximadamente a um RTT.

::: experiment tcp

## Perguntas de revisão

Q: Se o cliente envia SYN com seq = 7000, qual ack o servidor envia no SYN-ACK?
A: 7001, porque o SYN consome um número de sequência.

Q: O que significa receber RST em resposta a um SYN?
A: Que o host está alcançável, mas nenhum processo escuta naquela porta.

Q: Para que serve o estado TIME-WAIT?
A: Para poder reenviar o último ACK se ele se perder e evitar que segmentos antigos atrapalhem uma nova conexão com as mesmas portas.
