---
title: Sinais analógicos e digitais — bits, símbolos, frequência, amplitude e fase
summary: Como bits viram grandezas físicas, a diferença entre sinal analógico e digital, bits e símbolos, as três propriedades de uma onda e as degradações que todo sinal sofre.
order: 1
level: Iniciante
keywords:
  [
    sinal,
    signal,
    analógico,
    analog,
    digital,
    bit,
    símbolo,
    symbol,
    baud,
    frequência,
    frequency,
    amplitude,
    fase,
    phase,
    período,
    hertz,
    ruído,
    noise,
    atenuação,
    attenuation,
    distorção,
    interferência,
    decibel,
  ]
protocols: [ethernet]
labs: [physical]
tools: [monitoring, latency]
refs: [kurose, bonaventure, shannon-1948, nyquist-1928]
---

## Definição

A **camada física** transmite bits individuais por um meio. Para isso, cada bit (ou grupo de bits) é representado por uma grandeza física que varia no tempo — tensão elétrica num cabo de cobre, intensidade de luz numa fibra, uma onda eletromagnética no ar. Essa grandeza variável é o **sinal**.

## Analógico e digital

|         | Sinal analógico                         | Sinal digital                                             |
| ------- | --------------------------------------- | --------------------------------------------------------- |
| Valores | Contínuos: qualquer valor num intervalo | Discretos: um conjunto finito de níveis                   |
| Exemplo | Voz num telefone fixo antigo            | Níveis de tensão representando 0 e 1                      |
| Ruído   | Acumula-se e não pode ser separado      | O receptor decide o nível mais próximo e regenera o sinal |

Mesmo transmissões "digitais" viajam como formas de onda físicas; o que as torna digitais é que o receptor só precisa distinguir entre poucos níveis. Por isso repetidores digitais **regeneram** o sinal, eliminando o ruído acumulado, enquanto amplificadores analógicos amplificam o ruído junto.

## Bits e símbolos

Um **símbolo** é um estado do sinal mantido por um intervalo de tempo. Se o sinal tem M estados possíveis, cada símbolo carrega log₂ M bits.

| Níveis (M) | Bits por símbolo |
| ---------- | ---------------- |
| 2          | 1                |
| 4          | 2                |
| 16         | 4                |
| 1024       | 10               |

A **taxa de símbolos** é medida em **baud**; a **taxa de bits**, em bit/s:

```text
taxa de bits = taxa de símbolos × log₂ M
```

Exemplo: 1 milhão de símbolos por segundo com 16 níveis → 4 Mbit/s. Por isso "baud" e "bit/s" só coincidem quando há dois níveis.

## Propriedades de uma onda

Uma onda senoidal é descrita por três grandezas — e cada uma pode ser usada para carregar informação (modulação):

| Propriedade | Significado                                      | Unidade                              |
| ----------- | ------------------------------------------------ | ------------------------------------ |
| Amplitude   | Intensidade máxima do sinal                      | volts, ou potência em watts          |
| Frequência  | Quantos ciclos por segundo                       | hertz (Hz); período = 1 / frequência |
| Fase        | Deslocamento da onda em relação a uma referência | graus ou radianos                    |

Exemplo: uma onda de 2,4 GHz completa 2,4 bilhões de ciclos por segundo; seu período é cerca de 0,42 ns.

## Espectro e largura de banda

Todo sinal real é uma soma de senoides de várias frequências (análise de Fourier). A faixa de frequências que um meio deixa passar sem atenuação significativa é a sua **largura de banda**, em Hz. Ela limita a taxa de símbolos possível — tema de [Capacidade do canal](#learning/physical/capacidade-do-canal).

Atenção: "largura de banda" também é usada no sentido de taxa de dados (bit/s). O contexto diz qual é o sentido.

## Degradações

| Fenômeno      | O que é                                                               | Efeito                                     |
| ------------- | --------------------------------------------------------------------- | ------------------------------------------ |
| Atenuação     | Perda de potência com a distância                                     | O sinal fica fraco perto do ruído          |
| Ruído         | Energia aleatória somada ao sinal (térmico, elétrico)                 | Erros de decisão no receptor               |
| Interferência | Sinais de outras fontes na mesma faixa                                | Ruído estruturado; comum em rádio          |
| Distorção     | Componentes de frequência chegam com atrasos ou atenuações diferentes | Símbolos se espalham e invadem os vizinhos |

### Decibéis

Relações de potência são medidas em decibéis: dB = 10 × log₁₀(P₁ / P₂). Dobrar a potência é cerca de +3 dB; um ganho de 10 vezes é +10 dB; 1000 vezes é +30 dB. A atenuação de cabos é dada em dB por metro ou quilômetro.

::: lab physical

## Relação com cibersegurança

A camada física também é superfície de ataque: cabos podem ser grampeados, sinais de rádio podem ser captados a distância e interferências podem ser geradas de propósito (bloqueio). Fibra óptica é mais difícil de grampear sem ser percebida, e a cifragem nas camadas superiores protege o conteúdo independentemente do meio.

## Aplicação no NetAtlas

Problemas físicos aparecem nas camadas de cima como erros de quadro, perdas e retransmissões. **Monitoramento** mostra estado, velocidade nominal e taxas das interfaces locais configuradas; **Latência e perda** revela as perdas resultantes.

## Perguntas de revisão

Q: Por que sinais digitais toleram melhor o ruído em longas distâncias?
A: Porque o receptor só precisa decidir entre poucos níveis e pode regenerar o sinal, eliminando o ruído acumulado.

Q: Qual a taxa de bits de um sinal com 2 400 baud e 4 níveis?
A: 2 400 × log₂ 4 = 4 800 bit/s.

Q: Uma relação de potência de 100 vezes equivale a quantos dB?
A: 10 × log₁₀ 100 = 20 dB.
