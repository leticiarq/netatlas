---
title: Comutação de circuitos e de pacotes
summary: Duas formas de compartilhar enlaces — reservar recursos de ponta a ponta ou enviar pacotes que disputam filas — com cálculos de atraso e o motivo de a Internet usar pacotes.
order: 8
level: Intermediário
keywords:
  [
    comutação,
    switching,
    circuito,
    circuit,
    pacote,
    packet,
    store and forward,
    armazena e encaminha,
    fila,
    multiplexação estatística,
    tdm,
    fdm,
  ]
protocols: [ipv4, ethernet]
labs: [performance, real-latency]
tools: [latency]
refs: [kurose, bonaventure, rfc1122]
---

## O problema

Uma rede tem muito mais usuários do que enlaces. É preciso decidir como os enlaces serão divididos entre as conversas. Há duas respostas clássicas:

- **Comutação de circuitos:** antes de conversar, reserva-se um caminho com capacidade fixa de ponta a ponta. Era o modelo da telefonia tradicional.
- **Comutação de pacotes:** nada é reservado; cada mensagem é dividida em pacotes que disputam os enlaces conforme chegam. É o modelo da Internet.

## Comutação de circuitos

Ao estabelecer o circuito, cada enlace do caminho dedica uma fração da sua capacidade à conversa — uma faixa de frequências (**FDM**) ou intervalos de tempo fixos (**TDM**). Enquanto o circuito existir, essa fração é exclusiva, mesmo em silêncio.

Vantagens: taxa garantida e atraso constante. Desvantagens: tempo para estabelecer o circuito e desperdício quando a conversa não usa a capacidade reservada.

## Comutação de pacotes

Cada pacote carrega no cabeçalho o endereço de destino. Os comutadores usam **armazena e encaminha** (store and forward): recebem o pacote inteiro, verificam e só então o transmitem pelo enlace de saída. Se o enlace está ocupado, o pacote espera numa **fila**; se a fila enche, pacotes são **descartados**.

Vantagens: nenhum recurso fica parado; muitos usuários com tráfego intermitente compartilham bem o mesmo enlace. Desvantagens: atraso variável (jitter) e possibilidade de perda.

## Fórmulas e unidades

Atraso de transmissão de um pacote de L bits num enlace de R bit/s:

```text
d_trans = L / R
```

Com armazena e encaminha, um pacote atravessa N enlaces iguais (N − 1 roteadores) em pelo menos:

```text
d_total = N × L / R      (ignorando propagação, fila e processamento)
```

Exemplo: L = 12 000 bits (1500 bytes), R = 100 Mbit/s, N = 3. Cada transmissão leva 120 µs; o total mínimo é 360 µs. Para P pacotes em sequência, o último chega em (N + P − 1) × L / R, porque os enlaces trabalham em paralelo como uma linha de montagem.

## Multiplexação estatística: um exemplo numérico

Um enlace de 1 Mbit/s é compartilhado por usuários que, quando ativos, transmitem a 100 kbit/s, mas ficam ativos só 10% do tempo.

- **Circuitos:** no máximo 10 usuários, pois cada um reserva 100 kbit/s.
- **Pacotes:** com 35 usuários, a probabilidade de mais de 10 estarem ativos ao mesmo tempo é de cerca de 0,0004 (cálculo binomial apresentado por Kurose e Ross). Na quase totalidade do tempo, o enlace atende 35 usuários sem fila.

Esse ganho vem de o tráfego de dados ser **em rajadas**: períodos de atividade intercalados com silêncio.

## Comparação

| Característica             | Circuitos                    | Pacotes                     |
| -------------------------- | ---------------------------- | --------------------------- |
| Reserva de recursos        | Sim, de ponta a ponta        | Não                         |
| Estabelecimento            | Obrigatório antes de enviar  | Não há (no IP)              |
| Atraso                     | Constante                    | Variável, depende das filas |
| Perda por congestionamento | Não; a chamada é recusada    | Sim, quando a fila enche    |
| Aproveitamento do enlace   | Baixo com tráfego em rajadas | Alto                        |
| Exemplo                    | Telefonia fixa tradicional   | Internet                    |

## E a qualidade de serviço?

Como a comutação de pacotes não garante taxa, aplicações sensíveis a atraso (voz, vídeo) dependem de **folga de capacidade**, de mecanismos de priorização (QoS) e de técnicas na própria aplicação, como buffers de reprodução. Ver [Disponibilidade e QoS](#learning/performance/disponibilidade-e-qos).

## Aplicação no NetAtlas

A ferramenta **Latência e perda** mede RTT, variação de atraso e perda para um destino autorizado — consequências diretas da comutação de pacotes. Valores que oscilam ao longo do dia costumam refletir filas em enlaces congestionados.

::: lab performance

## Erros comuns

- **"Comutação de pacotes é sempre mais lenta."** Sem fila, o atraso é baixo; o problema é a variação sob carga.
- **"Pacotes perdidos indicam defeito."** Descarte por fila cheia é comportamento normal sob congestionamento; os protocolos de transporte reagem a ele.

## Perguntas de revisão

Q: Quanto tempo leva para transmitir 1500 bytes num enlace de 10 Mbit/s?
A: 12 000 bits / 10 000 000 bit/s = 1,2 ms.

Q: Por que a comutação de pacotes atende mais usuários do que circuitos no exemplo de tráfego em rajadas?
A: Porque raramente todos estão ativos ao mesmo tempo; a capacidade não fica reservada para quem está em silêncio.

Q: O que acontece com um pacote que chega a uma fila cheia?
A: É descartado; cabe ao transporte (por exemplo, o TCP) detectar a perda e retransmitir, se for o caso.
