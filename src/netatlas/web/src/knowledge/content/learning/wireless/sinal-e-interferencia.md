---
title: Frequências, canais, intensidade de sinal e interferência
summary: As faixas de 2,4, 5 e 6 GHz, canais sobrepostos e não sobrepostos, RSSI e dBm, relação sinal-ruído, interferência e como posicionar pontos de acesso.
order: 2
level: Intermediário
keywords:
  [
    frequência,
    faixa,
    band,
    2.4 ghz,
    5 ghz,
    6 ghz,
    canal,
    channel,
    sobreposição,
    overlap,
    rssi,
    dbm,
    snr,
    relação sinal-ruído,
    interferência,
    interference,
    cocanal,
    canal adjacente,
    atenuação,
    obstáculos,
    potência,
    posicionamento,
  ]
protocols: [ethernet]
labs: [physical]
tools: [latency]
refs: [ieee-80211, kurose, shannon-1948, netacad-essentials]
---

## Faixas de frequência

O Wi-Fi opera em faixas não licenciadas, compartilhadas com outros equipamentos:

| Faixa   | Alcance                         | Canais                                                                     | Observações                                                            |
| ------- | ------------------------------- | -------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| 2,4 GHz | Maior; atravessa melhor paredes | Poucos canais não sobrepostos de 20 MHz (1, 6 e 11 na maioria das regiões) | Muito congestionada; divide espaço com Bluetooth, micro-ondas e outros |
| 5 GHz   | Médio                           | Muitos canais; permite 40, 80 e 160 MHz                                    | Alguns canais exigem detecção de radar (DFS)                           |
| 6 GHz   | Menor                           | Muitos canais largos                                                       | Disponível em Wi-Fi 6E e 7, conforme regulamentação de cada país       |

Frequências mais altas sofrem mais atenuação com distância e obstáculos, mas oferecem mais espectro livre.

## Canais e sobreposição

Na faixa de 2,4 GHz, os canais são numerados a cada 5 MHz, mas cada transmissão ocupa cerca de 20 MHz. Por isso canais vizinhos se sobrepõem. Usar os canais 1, 6 e 11 evita sobreposição entre APs próximos.

| Tipo de interferência        | O que acontece                                        | Efeito                                              |
| ---------------------------- | ----------------------------------------------------- | --------------------------------------------------- |
| Cocanal (mesmo canal)        | APs e clientes se ouvem e revezam o meio pelo CSMA/CA | Capacidade dividida, mas transmissões organizadas   |
| Canal adjacente (sobreposto) | Os sinais se misturam sem que um reconheça o outro    | Erros e retransmissões; geralmente pior que cocanal |

Canais largos (80 ou 160 MHz) aumentam a taxa de um cliente, mas reduzem o número de canais independentes; em ambientes com muitos APs, canais mais estreitos podem render mais no total.

## Intensidade de sinal

A potência recebida é medida em **dBm** (decibéis relativos a 1 miliwatt). Valores são negativos: −40 dBm é forte, −90 dBm é muito fraco.

| Potência recebida | Interpretação aproximada         |
| ----------------- | -------------------------------- |
| −30 a −50 dBm     | Excelente                        |
| −50 a −67 dBm     | Boa; suficiente para voz e vídeo |
| −67 a −75 dBm     | Razoável; taxas menores          |
| abaixo de −80 dBm | Instável                         |

Cada 3 dB a menos é metade da potência; cada 10 dB, um décimo. O **RSSI** exibido pelos dispositivos é uma medida relacionada, às vezes em escala própria do fabricante.

## Relação sinal-ruído

O que define a qualidade não é só o sinal, mas o **SNR**: a diferença, em dB, entre o sinal e o ruído de fundo. Um sinal de −65 dBm com ruído de −95 dBm dá SNR de 30 dB (bom). O mesmo sinal com ruído de −75 dBm dá 10 dB (ruim). O SNR determina a modulação possível e, pelo teorema de Shannon, a capacidade — ver [Capacidade do canal](#learning/physical/capacidade-do-canal).

## O que atenua o sinal

- **Distância:** a potência cai rapidamente com a distância.
- **Obstáculos:** concreto, metal, espelhos, aquários e o próprio corpo humano.
- **Múltiplos percursos:** reflexões que chegam com atrasos diferentes; o OFDM e o MIMO aproveitam ou compensam esse efeito.

## Boas práticas de posicionamento

1. AP em posição central e elevada, longe de metal e de outros equipamentos de rádio.
2. Mais APs com potência moderada, em vez de um AP com potência máxima.
3. Canais planejados para que APs vizinhos não se sobreponham.
4. Ligar os APs por cabo sempre que possível, em vez de repetidores sem fio.
5. Medir com ferramentas de análise de espectro e de site survey antes de concluir.

::: lab physical

## Relação com cibersegurança

Um sinal que alcança a rua permite tentativas de ataque de fora do prédio. Reduzir a potência para cobrir apenas o necessário diminui essa exposição — mas não substitui cifragem forte. Interferência intencional pode tornar a rede indisponível.

## Aplicação no NetAtlas

**Latência e perda** até um destino próximo e autorizado (como o gateway local) ajuda a perceber problemas de rádio: RTT de poucos milissegundos com perda zero indica enlace saudável; perdas e jitter altos no primeiro salto sugerem interferência ou sinal fraco.

## Perguntas de revisão

Q: Quais canais de 2,4 GHz não se sobrepõem na maioria das regiões?
A: Os canais 1, 6 e 11.

Q: −60 dBm é mais forte ou mais fraco que −70 dBm?
A: Mais forte; são 10 dB a mais, ou seja, dez vezes a potência.

Q: Por que interferência de canal adjacente costuma ser pior que cocanal?
A: Porque no cocanal os dispositivos se reconhecem e revezam o meio; no adjacente, os sinais se misturam sem coordenação.
