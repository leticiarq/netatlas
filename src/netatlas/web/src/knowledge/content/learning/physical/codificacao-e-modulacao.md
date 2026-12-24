---
title: Codificação de linha e modulação — NRZ, Manchester, ASK, FSK, PSK e QAM
summary: Como bits viram níveis de tensão (codificação de linha) ou variações de uma portadora (modulação), sincronização de relógio, eficiência espectral e o compromisso entre taxa e robustez.
order: 3
level: Intermediário
keywords:
  [
    codificação,
    encoding,
    codificação de linha,
    line coding,
    nrz,
    nrz-l,
    nrzi,
    manchester,
    sincronização,
    clock recovery,
    modulação,
    modulation,
    portadora,
    carrier,
    ask,
    fsk,
    psk,
    qam,
    constelação,
    4b/5b,
    8b/10b,
  ]
protocols: [ethernet]
labs: [physical]
tools: [monitoring]
refs: [kurose, bonaventure, ieee-8023, ieee-80211]
---

## Dois problemas diferentes

- **Codificação de linha** (banda base): como representar bits diretamente com níveis de tensão ou de luz num cabo.
- **Modulação** (banda passante): como alterar uma **onda portadora** de alta frequência para transportar bits, quando o meio só aceita uma faixa de frequências — como o rádio.

## Sincronização: o problema oculto

O receptor precisa saber **quando** amostrar cada bit. Ele recupera o relógio a partir das **transições** do sinal. Uma longa sequência sem transições faz o relógio do receptor se desviar e contar bits a mais ou a menos.

## NRZ

No **NRZ-L** (Non-Return to Zero, nível), o bit 1 é um nível e o bit 0 é outro, durante todo o intervalo do bit.

- Simples e eficiente: um bit por símbolo.
- Problema: sequências longas de bits iguais não têm transições.

Variante **NRZI**: o bit 1 provoca uma transição e o 0 mantém o nível; resolve longas sequências de 1, mas não de 0.

## Manchester

Cada bit tem uma transição **no meio** do intervalo. Na convenção do IEEE 802.3: **0 é alto→baixo e 1 é baixo→alto**. (Há livros que usam a convenção oposta, a de G. E. Thomas; o laboratório do NetAtlas segue o IEEE.)

- Garante pelo menos uma transição por bit: o relógio se recupera sempre.
- Sem componente contínua média.
- Custo: o sinal muda até duas vezes por bit, exigindo o dobro de largura de banda do NRZ. Foi usado na Ethernet de 10 Mbit/s.

## Exemplo comparado

Bits: `1 0 1 1 0 0 0 1`

| Codificação       | Transições                                           | Observação                                        |
| ----------------- | ---------------------------------------------------- | ------------------------------------------------- |
| NRZ-L             | Só onde o bit muda                                   | Os três 0 seguidos formam um trecho sem transição |
| Manchester (IEEE) | Uma no meio de cada bit, mais algumas nas fronteiras | Relógio sempre recuperável                        |

::: lab physical

## Códigos de blocos

Padrões mais rápidos evitam o desperdício do Manchester usando **códigos de blocos**: grupos de bits são mapeados para grupos maiores escolhidos para ter transições suficientes. Exemplos: **4B/5B** (4 bits viram 5, eficiência de 80%) e **8B/10B** (80%), usados em Fast Ethernet e Gigabit Ethernet sobre fibra; **64B/66B** (cerca de 97%) em 10 Gigabit Ethernet.

## Modulação

A portadora é uma senoide; modula-se uma de suas propriedades:

| Técnica          | O que varia             | Característica                                     |
| ---------------- | ----------------------- | -------------------------------------------------- |
| ASK (amplitude)  | Amplitude               | Simples; sensível a ruído                          |
| FSK (frequência) | Frequência              | Robusta; pouco eficiente em banda                  |
| PSK (fase)       | Fase                    | Boa robustez; BPSK = 2 fases, QPSK = 4 fases       |
| QAM              | Amplitude e fase juntas | Alta eficiência: 16-QAM, 64-QAM, 256-QAM, 1024-QAM |

Num **diagrama de constelação**, cada símbolo possível é um ponto no plano amplitude-fase. Com 256-QAM há 256 pontos, cada um representando 8 bits. Quanto mais pontos, mais próximos eles ficam — e menos ruído é preciso para o receptor confundir um com outro.

Por isso o Wi-Fi e as redes móveis usam **modulação adaptativa**: com sinal forte e pouco ruído, esquemas densos (alta taxa); com sinal fraco, esquemas robustos (baixa taxa). Afastar-se do roteador reduz a taxa negociada.

## Relação com cibersegurança

Codificação e modulação não protegem dados: qualquer receptor com o equipamento certo decodifica o sinal. Confidencialidade exige cifragem nas camadas superiores (WPA3 no Wi-Fi, TLS fim a fim).

## Aplicação no NetAtlas

O laboratório da camada física desenha as formas de onda NRZ e Manchester para uma sequência de bits que você escolhe e marca as transições.

## Perguntas de revisão

Q: Por que o Manchester facilita a sincronização?
A: Porque toda célula de bit tem uma transição no meio, que o receptor usa para recuperar o relógio.

Q: Quantos bits cada símbolo carrega em 64-QAM?
A: log₂ 64 = 6 bits.

Q: Por que a taxa do Wi-Fi cai quando o usuário se afasta do ponto de acesso?
A: Porque a relação sinal-ruído piora e o sistema passa a modulações mais robustas, com menos bits por símbolo.
