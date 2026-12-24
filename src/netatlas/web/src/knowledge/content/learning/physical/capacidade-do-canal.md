---
title: Capacidade do canal — Nyquist e Shannon
summary: Os dois limites teóricos da taxa de transmissão — Nyquist para canais sem ruído e Shannon para canais com ruído — com exemplos calculados e o que eles explicam sobre redes reais.
order: 5
level: Avançado
keywords:
  [
    nyquist,
    shannon,
    capacidade,
    capacity,
    shannon-hartley,
    relação sinal-ruído,
    snr,
    signal to noise ratio,
    largura de banda,
    bandwidth,
    hertz,
    níveis,
    db,
    limite teórico,
  ]
protocols: [ethernet]
labs: [physical]
tools: [monitoring]
refs: [nyquist-1928, shannon-1948, kurose, bonaventure]
---

## A pergunta

Dado um meio com certa largura de banda (em Hz), qual é a maior taxa de bits possível? Dois resultados clássicos respondem, sob hipóteses diferentes.

## Teorema de Nyquist (canal sem ruído)

Harry Nyquist mostrou, em 1928, que um canal com largura de banda **B** Hz suporta no máximo **2B símbolos por segundo** sem que símbolos vizinhos se confundam. Com **M** níveis por símbolo:

```text
C_Nyquist = 2 × B × log₂ M     (bit/s)
```

Exemplo: canal de 3 000 Hz.

| Níveis (M) | Taxa máxima  |
| ---------- | ------------ |
| 2          | 6 000 bit/s  |
| 4          | 12 000 bit/s |
| 16         | 24 000 bit/s |

Pela fórmula, bastaria aumentar M indefinidamente. Na prática, o ruído impede: níveis muito próximos se confundem.

## Teorema de Shannon (canal com ruído)

Claude Shannon mostrou, em 1948, a capacidade máxima de um canal com ruído aleatório, considerando a **relação sinal-ruído** (SNR, a razão entre as potências do sinal e do ruído):

```text
C_Shannon = B × log₂(1 + SNR)     (bit/s; SNR como razão, não em dB)
```

Convertendo de dB: SNR = 10^(SNR_dB / 10).

Exemplo: canal de 3 000 Hz com SNR de 30 dB (razão 1000):

```text
C = 3000 × log₂(1001) ≈ 3000 × 9,97 ≈ 29 900 bit/s
```

Nenhuma técnica de codificação ultrapassa esse limite nesse canal. Abaixo dele, Shannon mostrou que existem códigos capazes de tornar a taxa de erros tão pequena quanto se queira.

## Usando os dois juntos

Shannon dá o teto; Nyquist diz quantos níveis seriam necessários para chegar perto dele. No exemplo acima: 29 900 = 2 × 3000 × log₂ M → log₂ M ≈ 5 → M ≈ 32 níveis.

## Exemplo moderno

Um canal Wi-Fi de 20 MHz com SNR de 25 dB (razão ≈ 316):

```text
C = 20 000 000 × log₂(317) ≈ 20 000 000 × 8,31 ≈ 166 Mbit/s
```

As taxas reais ficam abaixo por causa de sobrecargas de protocolo, intervalos de guarda e da disputa pelo meio. Canais mais largos (40, 80, 160 MHz) e várias antenas (MIMO, que cria fluxos espaciais paralelos) explicam como padrões recentes superam esse valor.

## O que os limites explicam

| Observação prática                    | Explicação                                                         |
| ------------------------------------- | ------------------------------------------------------------------ |
| A taxa do Wi-Fi cai com a distância   | O SNR cai, então a capacidade cai, e a modulação fica mais robusta |
| Canais mais largos dão mais taxa      | A capacidade cresce linearmente com B                              |
| Aumentar muito a potência rende pouco | A capacidade cresce só com o logaritmo do SNR                      |
| Fibra tem capacidade enorme           | Largura de banda imensa e ruído muito baixo                        |

::: lab physical

## Relação com cibersegurança

Interferência intencional reduz o SNR do canal e, portanto, sua capacidade — o princípio físico por trás do bloqueio de rádio. Por isso redes críticas não devem depender de um único enlace sem fio.

## Aplicação no NetAtlas

O laboratório da camada física calcula os limites de Nyquist e de Shannon para a largura de banda, o número de níveis e a relação sinal-ruído que você escolher.

## Perguntas de revisão

Q: Qual a capacidade de Shannon de um canal de 1 MHz com SNR de 15 (razão)?
A: 1 000 000 × log₂ 16 = 4 Mbit/s.

Q: Por que não se pode aumentar indefinidamente o número de níveis do Nyquist?
A: Porque com ruído os níveis próximos passam a ser confundidos; o limite real é dado por Shannon.

Q: Dobrar a largura de banda ou dobrar a potência: o que aumenta mais a capacidade?
A: Dobrar a largura de banda, que dobra a capacidade; dobrar a potência acrescenta cerca de 1 bit/s por Hz quando o SNR é alto.
