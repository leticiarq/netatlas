---
title: Multiplexação (FDM, TDM, WDM) e modos simplex, half-duplex e full-duplex
summary: Como vários sinais compartilham um mesmo meio — por frequência, por tempo ou por comprimento de onda — e como os modos de duplex definem quem pode transmitir em cada sentido.
order: 4
level: Intermediário
keywords:
  [
    multiplexação,
    multiplexing,
    fdm,
    tdm,
    wdm,
    dwdm,
    ofdm,
    ofdma,
    multiplexação estatística,
    simplex,
    half-duplex,
    full-duplex,
    duplex,
    descasamento de duplex,
    duplex mismatch,
  ]
protocols: [ethernet]
labs: [physical, performance]
tools: [monitoring]
refs: [kurose, bonaventure, ieee-8023, ieee-80211]
---

## Definição

**Multiplexação** é combinar vários fluxos de informação num único meio físico, de forma que o receptor consiga separá-los de novo (**demultiplexação**). O objetivo é aproveitar meios caros — uma fibra submarina, uma faixa de rádio — para muitas comunicações ao mesmo tempo.

## Por frequência: FDM

Cada fluxo recebe uma **faixa de frequências** própria, com bandas de guarda entre elas. Todos transmitem ao mesmo tempo.

Exemplos: rádio FM (cada emissora numa frequência), TV a cabo, canais de Wi-Fi.

O **OFDM**, usado no Wi-Fi e no 4G/5G, divide um canal em muitas subportadoras estreitas e ortogonais; cada uma carrega uma parte dos dados. Isso torna o sinal robusto a múltiplos percursos. O **OFDMA** atribui grupos de subportadoras a usuários diferentes.

## Por tempo: TDM

O tempo é dividido em **quadros**, e cada quadro em **intervalos** (slots); cada fluxo usa sempre o mesmo intervalo, com a capacidade total do meio, durante um tempo curto.

Exemplo: 4 fluxos num enlace de 4 Mbit/s com TDM síncrono — cada um tem 1 Mbit/s garantido, mesmo quando não tem nada a enviar.

**Multiplexação estatística** (a da comutação de pacotes) não reserva intervalos: quem tem dados usa o meio. Aproveita melhor a capacidade com tráfego em rajadas, ao custo de filas e atrasos variáveis. Ver [Comutação](#learning/fundamentals/comutacao).

## Por comprimento de onda: WDM

Na fibra óptica, vários lasers com **cores** (comprimentos de onda) diferentes compartilham a mesma fibra — é FDM aplicado à luz. O **DWDM** (denso) coloca dezenas de canais numa fibra, cada um com centenas de Gbit/s, multiplicando a capacidade sem novos cabos.

## Comparação

| Técnica     | Recurso dividido           | Exemplo                        |
| ----------- | -------------------------- | ------------------------------ |
| FDM / OFDM  | Frequência                 | Rádio, Wi-Fi, 4G/5G            |
| TDM         | Tempo, em intervalos fixos | Telefonia digital tradicional  |
| Estatística | Tempo, sob demanda         | Comutação de pacotes, Internet |
| WDM         | Comprimento de onda        | Backbones de fibra             |

## Simplex, half-duplex e full-duplex

| Modo        | Sentidos  | Simultâneo?         | Exemplo                                                    |
| ----------- | --------- | ------------------- | ---------------------------------------------------------- |
| Simplex     | Apenas um | —                   | Transmissão de TV aberta                                   |
| Half-duplex | Os dois   | Não; um de cada vez | Rádio comunicador; Wi-Fi num mesmo canal; Ethernet com hub |
| Full-duplex | Os dois   | Sim                 | Ethernet com switch; telefone                              |

Em par trançado, o full-duplex usa pares separados (ou técnicas de cancelamento de eco) para cada sentido. Num enlace full-duplex de 1 Gbit/s, cada sentido tem 1 Gbit/s.

### Descasamento de duplex

Se uma ponta do cabo opera em full-duplex e a outra em half-duplex, a ponta half detecta "colisões" quando a outra transmite enquanto ela própria envia, e descarta quadros. O enlace funciona, mas lento e com erros — um problema clássico quando um lado tem configuração fixa e o outro usa autonegociação.

## Relação com cibersegurança e disponibilidade

Meios multiplexados concentram muito tráfego: o rompimento de uma fibra DWDM afeta milhares de clientes. Por isso operadoras usam caminhos físicos diversos. Em rádio, interferência intencional numa faixa afeta todos os canais que a compartilham.

## Aplicação no NetAtlas

**Monitoramento** registra estado, velocidade nominal e taxas das interfaces locais configuradas; vazão muito abaixo da velocidade nominal numa interface cabeada pode indicar descasamento de duplex, a confirmar nos contadores de erro do sistema operacional.

## Perguntas de revisão

Q: Qual a diferença entre TDM síncrono e multiplexação estatística?
A: No TDM síncrono cada fluxo tem intervalos fixos, mesmo sem dados; na estatística, o meio é usado por quem tem dados no momento.

Q: O que é WDM?
A: Multiplexação por comprimento de onda: vários canais ópticos de cores diferentes numa mesma fibra.

Q: Qual o sintoma típico de descasamento de duplex?
A: Enlace funcionando, mas lento e com erros e colisões registrados em uma das pontas.
