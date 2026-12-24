---
title: Controle de fluxo e controle de congestionamento
summary: Duas razões diferentes para o TCP desacelerar — o receptor e a rede — com janela anunciada, janela de congestionamento, partida lenta, AIMD, CUBIC e ECN.
order: 6
level: Avançado
keywords:
  [
    controle de fluxo,
    flow control,
    janela,
    window,
    rwnd,
    cwnd,
    congestionamento,
    congestion,
    partida lenta,
    slow start,
    aimd,
    cubic,
    bbr,
    ecn,
    vazão,
    throughput,
    produto banda-atraso,
  ]
protocols: [tcp, quic]
labs: [performance, tcp-udp]
tools: [latency, monitoring]
refs: [rfc9293, rfc5681, rfc9438, rfc3168, rfc7323, kurose, bonaventure]
---

## Dois problemas diferentes

|                     | Controle de fluxo                                  | Controle de congestionamento                                    |
| ------------------- | -------------------------------------------------- | --------------------------------------------------------------- |
| Protege             | O **receptor**                                     | A **rede**                                                      |
| Problema            | Emissor rápido enche o buffer de um receptor lento | Muitos emissores enchem as filas dos roteadores                 |
| Informação          | Janela anunciada pelo receptor (rwnd)              | Inferida pelo emissor a partir de perdas, atrasos ou marcas ECN |
| Variável no emissor | rwnd                                               | cwnd                                                            |

O emissor TCP respeita os dois limites ao mesmo tempo: a quantidade de bytes não confirmados nunca passa de **mínimo(rwnd, cwnd)**.

## Controle de fluxo

Cada segmento TCP leva, no campo **Janela**, quanto espaço livre o receptor tem no buffer. Se a aplicação receptora lê devagar, a janela diminui; com janela zero, o emissor para e envia sondagens periódicas até ela reabrir.

O campo tem 16 bits (até 65 535 bytes). Em enlaces rápidos e distantes isso é pouco, então a opção **escala de janela** (RFC 7323) multiplica o valor por uma potência de 2.

### Produto banda-atraso

Para manter um enlace cheio, a janela precisa cobrir o que "cabe no cano":

```text
BDP = largura de banda × RTT
```

Com 100 Mbit/s e RTT de 80 ms: 100 000 000 × 0,08 = 8 000 000 bits = 1 MB. Uma janela de 64 KB limitaria a vazão a cerca de 64 KB / 80 ms ≈ 6,5 Mbit/s, mesmo num enlace de 100 Mbit/s.

## Por que o congestionamento é perigoso

Quando a taxa de chegada se aproxima da capacidade, as filas crescem (mais atraso) e transbordam (perdas). As perdas causam retransmissões, que aumentam ainda mais a carga. No limite, a rede trabalha muito e entrega pouco — o **colapso por congestionamento**, observado na Internet em 1986 e que motivou os algoritmos atuais.

## O controle de congestionamento clássico do TCP

O emissor mantém a **janela de congestionamento** (cwnd), em segmentos:

1. **Partida lenta (slow start):** cwnd começa pequena (tipicamente 10 segmentos hoje) e **dobra a cada RTT**, enquanto não houver perda e cwnd for menor que um limiar (ssthresh).
2. **Prevenção de congestionamento:** acima do limiar, cwnd cresce **um segmento por RTT** (aumento aditivo).
3. **Perda detectada por três ACKs duplicados:** cwnd cai pela metade (diminuição multiplicativa) e a transmissão continua — **recuperação rápida**.
4. **Perda detectada por temporizador:** sinal grave; cwnd volta ao mínimo e a partida lenta recomeça.

O padrão de crescimento linear e queda pela metade se chama **AIMD** (additive increase, multiplicative decrease). Ele produz o característico "dente de serra" da vazão e tende a dividir a capacidade de forma justa entre conexões com RTT semelhante.

### Vazão aproximada

Para uma conexão em regime AIMD, a vazão média é cerca de 0,75 × cwnd_máx / RTT. Kurose e Ross mostram também como a vazão cai com a raiz quadrada da taxa de perda: perdas pequenas já limitam conexões longas e rápidas.

## Algoritmos modernos

- **CUBIC** (RFC 9438): padrão em muitos sistemas; cresce a janela por uma função cúbica do tempo desde a última perda, ocupando melhor enlaces de alta capacidade e grande RTT.
- **BBR:** estima a largura de banda do gargalo e o RTT mínimo, em vez de esperar perdas; procura evitar filas cheias.
- **ECN** (RFC 3168): roteadores marcam pacotes em vez de descartá-los quando a fila começa a crescer; o receptor ecoa a marca e o emissor reduz a taxa sem precisar perder dados.

## Filas grandes demais

Buffers enormes em roteadores domésticos evitam perdas, mas deixam filas de centenas de milissegundos se formarem — o **bufferbloat**. O resultado é latência alta para tudo, sobretudo quando alguém faz upload. Técnicas de gerenciamento ativo de fila reduzem o problema.

::: lab performance

## Relação com cibersegurança

Fluxos que não respeitam controle de congestionamento (como inundações UDP) prejudicam todos os outros. Em ataques de negação de serviço, o objetivo é justamente saturar filas e enlaces. Monitorar perda e atraso ajuda a detectar essas condições.

## Aplicação no NetAtlas

**Latência e perda** mostra RTT e perda — os dois fatores que mais limitam a vazão do TCP. **Monitoramento** registra amostras ao longo do tempo, o que ajuda a relacionar horários de lentidão com aumento de atraso.

## Perguntas de revisão

Q: Qual a diferença entre controle de fluxo e de congestionamento?
A: O de fluxo evita sobrecarregar o receptor, com a janela anunciada; o de congestionamento evita sobrecarregar a rede, com a janela de congestionamento.

Q: Qual janela mínima mantém cheio um enlace de 50 Mbit/s com RTT de 40 ms?
A: 50 000 000 × 0,04 = 2 000 000 bits, ou 250 000 bytes.

Q: Como o TCP reage a três ACKs duplicados e a um estouro de temporizador?
A: Aos ACKs duplicados, reduz a janela pela metade e continua; ao temporizador, volta à janela mínima e reinicia a partida lenta.
