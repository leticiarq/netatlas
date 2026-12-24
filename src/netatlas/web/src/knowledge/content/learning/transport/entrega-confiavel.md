---
title: Entrega confiável — confirmações, temporizadores e retransmissão
summary: Como construir um canal confiável sobre uma rede que perde pacotes — checksum, ACK, números de sequência, temporizador, stop-and-wait, janelas deslizantes e como o TCP aplica tudo isso.
order: 5
level: Intermediário
keywords:
  [
    confiabilidade,
    reliability,
    retransmissão,
    retransmission,
    ack,
    confirmação,
    temporizador,
    timeout,
    rto,
    rtt,
    stop-and-wait,
    pare e espere,
    janela deslizante,
    sliding window,
    go-back-n,
    repetição seletiva,
    sack,
    ack duplicado,
    fast retransmit,
  ]
protocols: [tcp, quic]
labs: [tcp-udp, tcp-handshake]
tools: [latency]
refs: [kurose, rfc9293, rfc6298, rfc5681, bonaventure]
---

## O problema

A camada de rede é de **melhor esforço**: pacotes podem ser corrompidos, perdidos, duplicados ou chegar fora de ordem. Aplicações como transferência de arquivos, porém, precisam receber exatamente os bytes enviados, na ordem. A **transferência confiável de dados** resolve isso com quatro ferramentas combinadas.

| Ferramenta          | Problema que resolve                                 |
| ------------------- | ---------------------------------------------------- |
| Checksum            | Detectar bits corrompidos                            |
| Confirmação (ACK)   | Informar ao emissor o que chegou                     |
| Temporizador        | Perceber que algo se perdeu (dado ou confirmação)    |
| Número de sequência | Distinguir dados novos de retransmissões e reordenar |

## Stop-and-wait (pare e espere)

O protocolo mais simples: envia um segmento, espera o ACK, só então envia o próximo. Se o temporizador expirar, retransmite.

Funciona, mas é lento. Utilização do enlace:

```text
U = (L / R) / (RTT + L / R)
```

Exemplo: segmento de 1500 bytes (12 000 bits), enlace de 1 Gbit/s, RTT de 30 ms. O tempo de transmissão é 12 µs; a utilização é 0,012 / 30,012 ≈ 0,04%. O enlace fica quase sempre ocioso esperando confirmações.

::: lab tcp-udp

## Janelas deslizantes (pipelining)

A solução é enviar **vários segmentos antes de receber confirmações**, até um limite chamado **janela**. Com N segmentos em trânsito, a utilização se multiplica por N (até o limite do enlace). Isso exige números de sequência maiores e buffers nos dois lados.

Duas estratégias clássicas para tratar perdas:

| Estratégia         | Receptor                                                 | Em caso de perda                                    |
| ------------------ | -------------------------------------------------------- | --------------------------------------------------- |
| Go-Back-N          | Aceita apenas em ordem; confirma cumulativamente         | Retransmite o segmento perdido e todos os seguintes |
| Repetição seletiva | Guarda segmentos fora de ordem; confirma individualmente | Retransmite só o segmento perdido                   |

## Como o TCP faz

O TCP combina ideias das duas:

- **ACKs cumulativos:** o número de confirmação indica o próximo byte esperado.
- **Buffer fora de ordem:** a maioria das implementações guarda segmentos que chegaram adiantados.
- **SACK (opcional):** o receptor informa blocos recebidos além da lacuna, e o emissor retransmite só o que falta.
- **Um temporizador de retransmissão** (RTO) para o segmento mais antigo não confirmado.
- **Retransmissão rápida:** ao receber **três ACKs duplicados**, o emissor retransmite o segmento sem esperar o temporizador — sinal de que um segmento se perdeu, mas os seguintes chegaram.

## Calculando o temporizador

Um RTO curto demais causa retransmissões desnecessárias; longo demais, demora para recuperar perdas. O TCP mede o RTT e mantém uma média suavizada e uma estimativa da variação (RFC 6298):

```text
SRTT   = (1 − α) × SRTT + α × RTT_amostra          (α = 1/8)
RTTVAR = (1 − β) × RTTVAR + β × |SRTT − RTT_amostra|   (β = 1/4)
RTO    = SRTT + 4 × RTTVAR     (mínimo recomendado de 1 s)
```

A cada expiração, o RTO dobra (recuo exponencial), evitando agravar um congestionamento.

## Exemplo

O emissor envia segmentos com bytes 1–1000, 1001–2000, 2001–3000 e 3001–4000. O segundo se perde.

1. Receptor recebe 1–1000 e responde ACK 1001.
2. Recebe 2001–3000 (fora de ordem), guarda e responde ACK 1001 (duplicado).
3. Recebe 3001–4000, guarda e responde ACK 1001 (duplicado).
4. Com mais um ACK duplicado, o emissor retransmite 1001–2000.
5. O receptor completa a lacuna e responde ACK 4001, confirmando tudo de uma vez.

## Relação com cibersegurança e diagnóstico

Retransmissões frequentes numa captura indicam perda no caminho ou congestionamento. Muitos ACKs duplicados apontam perdas isoladas; RTOs repetidos indicam perdas graves ou caminho interrompido. Esses sinais ajudam a distinguir problemas de rede de problemas da aplicação.

## Aplicação no NetAtlas

**Latência e perda** mede RTT e perda com ICMP para um destino autorizado. Uma perda de alguns por cento já força o TCP a retransmitir e reduzir sua janela, o que se percebe como lentidão.

## Perguntas de revisão

Q: Por que o stop-and-wait aproveita mal enlaces rápidos e distantes?
A: Porque o tempo de transmissão é pequeno comparado ao RTT; o emissor passa quase todo o tempo esperando confirmações.

Q: O que três ACKs duplicados indicam ao emissor TCP?
A: Que um segmento provavelmente se perdeu enquanto os seguintes chegaram; ele retransmite sem esperar o temporizador.

Q: Por que o RTO considera a variação do RTT, e não apenas a média?
A: Porque em redes com atraso variável um RTO baseado só na média causaria retransmissões desnecessárias.
