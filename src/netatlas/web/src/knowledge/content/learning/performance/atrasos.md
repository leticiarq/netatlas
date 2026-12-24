---
title: Atrasos — transmissão, propagação, processamento e fila
summary: As quatro componentes do atraso em cada nó, como calculá-las, qual domina em cada cenário, RTT, produto banda-atraso e intensidade de tráfego.
order: 2
level: Intermediário
keywords:
  [
    atraso,
    delay,
    latência,
    latency,
    transmissão,
    transmission delay,
    propagação,
    propagation delay,
    processamento,
    processing delay,
    fila,
    queuing delay,
    rtt,
    round trip time,
    intensidade de tráfego,
    traffic intensity,
    produto banda-atraso,
  ]
protocols: [icmp, tcp]
labs: [performance, real-latency]
tools: [latency, dashboard]
refs: [kurose, bonaventure, rfc6298]
---

## O atraso nodal

Cada vez que um pacote passa por um nó (roteador ou switch), ele sofre quatro atrasos:

```text
d_nodal = d_proc + d_fila + d_trans + d_prop
```

| Atraso        | Causa                                             | Depende de                              | Ordem de grandeza típica |
| ------------- | ------------------------------------------------- | --------------------------------------- | ------------------------ |
| Processamento | Ler o cabeçalho, verificar erros, decidir a saída | Equipamento                             | Microssegundos           |
| Fila          | Esperar a vez de transmitir no enlace de saída    | Carga do enlace                         | De zero a centenas de ms |
| Transmissão   | Colocar todos os bits do pacote no enlace         | Tamanho do pacote (L) e taxa (R): L / R | De µs a ms               |
| Propagação    | O sinal viajar de uma ponta à outra do enlace     | Distância (d) e velocidade (s): d / s   | De µs a centenas de ms   |

## Transmissão versus propagação

É a distinção mais confundida:

- **Transmissão** é o tempo de **empurrar** os bits para o fio. Não depende da distância.
- **Propagação** é o tempo de um bit **viajar** pelo fio. Não depende da taxa.

Analogia: uma fila de passageiros embarca num ônibus por uma única porta. O tempo para todos subirem depende de quantos são e de quão rápido cada um passa pela porta — é a transmissão. O tempo da viagem até o destino depende só da distância e da velocidade do ônibus — é a propagação. Uma porta mais larga não encurta a estrada, e uma estrada mais curta não acelera o embarque.

## Exemplos calculados

Pacote de 1500 bytes (12 000 bits):

| Cenário                             | d_trans = L / R | d_prop = d / s                        | Dominante   |
| ----------------------------------- | --------------- | ------------------------------------- | ----------- |
| LAN de 1 Gbit/s, 100 m de cabo      | 12 µs           | 0,5 µs                                | Transmissão |
| Enlace de 10 Mbit/s, 100 m          | 1,2 ms          | 0,5 µs                                | Transmissão |
| Fibra de 1 Gbit/s, 3 000 km         | 12 µs           | 15 ms                                 | Propagação  |
| Satélite geoestacionário, 10 Mbit/s | 1,2 ms          | cerca de 120 ms por subida ou descida | Propagação  |

(Velocidade de propagação considerada: 2 × 10⁸ m/s em cabo e fibra.)

::: lab performance

## Atraso de fila e intensidade de tráfego

Se pacotes de L bits chegam a uma taxa média de a pacotes por segundo num enlace de R bit/s, a **intensidade de tráfego** é:

```text
I = L × a / R
```

| Intensidade    | Comportamento da fila                              |
| -------------- | -------------------------------------------------- |
| I próximo de 0 | Atraso de fila quase nulo                          |
| I perto de 1   | Atraso de fila cresce muito rapidamente            |
| I maior que 1  | A fila cresce sem limite e pacotes são descartados |

Mesmo com I = 0,8 em média, rajadas criam filas temporárias. Por isso enlaces com utilização média alta têm latência variável.

## RTT

O **RTT** (round-trip time) é o tempo de ida e volta: a soma de todos os atrasos até o destino, do tempo de resposta do destino e de todos os atrasos na volta. É o que o ping mede. O RTT mínimo de uma série se aproxima da soma de propagação e transmissão (filas vazias); a diferença entre média e mínimo indica quanto as filas contribuíram.

## Produto banda-atraso

Quantos bits "cabem" no enlace em trânsito:

```text
BDP = R × d_prop
```

Num enlace de 1 Gbit/s com 15 ms de propagação, cabem 15 milhões de bits (cerca de 1,9 MB) "no fio" ao mesmo tempo. Isso explica por que protocolos que esperam confirmação a cada pacote desperdiçam enlaces longos e rápidos.

## Latência de ponta a ponta

Com N enlaces iguais e filas vazias:

```text
d_total = N × (d_proc + d_trans + d_prop)
```

Na prática, cada salto tem valores diferentes; o traceroute mostra o RTT acumulado até cada um.

## Relação com cibersegurança

Ataques de negação de serviço buscam levar a intensidade de tráfego acima de 1 em algum enlace, fazendo atrasos e perdas explodirem para todos. Atrasos anormais e persistentes num caminho também podem indicar desvio de rota.

## Aplicação no NetAtlas

**Latência e perda** mede RTT mínimo, médio e máximo para um destino autorizado. Compare: se o mínimo é baixo e a média é alta, há fila; se o mínimo já é alto, a distância (propagação) domina.

::: experiment latency

## Perguntas de revisão

Q: Quanto tempo leva para transmitir 1 000 bytes num enlace de 8 Mbit/s?
A: 8 000 bits / 8 000 000 bit/s = 1 ms.

Q: Aumentar a taxa do enlace reduz o atraso de propagação?
A: Não. A propagação depende só da distância e da velocidade do sinal no meio.

Q: O que acontece com a fila quando a intensidade de tráfego passa de 1?
A: Cresce sem limite; o buffer enche e pacotes passam a ser descartados.
