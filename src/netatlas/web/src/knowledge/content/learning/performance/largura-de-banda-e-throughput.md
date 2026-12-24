---
title: Largura de banda, throughput, goodput e gargalos
summary: A diferença entre capacidade nominal, vazão medida e dados úteis entregues, como o gargalo limita uma transferência e como fazer contas com bits e bytes sem errar.
order: 1
level: Iniciante
keywords:
  [
    largura de banda,
    bandwidth,
    throughput,
    vazão,
    goodput,
    gargalo,
    bottleneck,
    capacidade,
    bit,
    byte,
    mbps,
    mb/s,
    velocidade da internet,
    utilização,
    overhead,
  ]
protocols: [tcp, ethernet]
labs: [performance]
tools: [monitoring, dashboard]
refs: [kurose, bonaventure, rfc5681]
---

## Três medidas diferentes

| Medida                            | Pergunta                                                           | Exemplo                                                        |
| --------------------------------- | ------------------------------------------------------------------ | -------------------------------------------------------------- |
| **Largura de banda** (capacidade) | Quantos bits por segundo o enlace consegue transmitir no máximo?   | Porta Ethernet de 1 Gbit/s                                     |
| **Throughput** (vazão)            | Quantos bits por segundo realmente passaram, num intervalo?        | 620 Mbit/s medidos durante um download                         |
| **Goodput**                       | Quantos bits por segundo de **dados úteis da aplicação** chegaram? | 590 Mbit/s do arquivo, descontados cabeçalhos e retransmissões |

Sempre vale: goodput ≤ throughput ≤ largura de banda do gargalo.

## Bits e bytes

Velocidades de rede são dadas em **bits por segundo**; tamanhos de arquivos, em **bytes**. Um byte tem 8 bits.

```text
100 Mbit/s ÷ 8 = 12,5 MB/s
Arquivo de 1 GB a 100 Mbit/s: 8 000 Mbit ÷ 100 Mbit/s = 80 s (no mínimo)
```

Atenção aos prefixos: em redes, "mega" é 10⁶; em sistemas de arquivos, às vezes se usa 2²⁰ (mebibyte, MiB). A diferença é de cerca de 5%.

## O gargalo

Numa transferência que atravessa vários enlaces, a vazão máxima é limitada pelo enlace de menor capacidade disponível — o **gargalo**.

Exemplo: servidor com 10 Gbit/s, backbone com folga, acesso doméstico de 300 Mbit/s, Wi-Fi do quarto entregando 120 Mbit/s. O gargalo é o Wi-Fi: o download não passará de cerca de 120 Mbit/s, por mais rápido que seja o plano contratado.

Quando o enlace é compartilhado, a capacidade disponível é dividida: 10 downloads simultâneos num enlace de 1 Gbit/s tendem a receber cerca de 100 Mbit/s cada, se o controle de congestionamento for justo.

## Por que o throughput fica abaixo da capacidade

1. **Overhead de protocolos:** cabeçalhos Ethernet, IP e TCP consomem de 3% a 5% em pacotes grandes — muito mais em pacotes pequenos.
2. **Disputa pelo meio:** no Wi-Fi, o tempo de espera e as confirmações reduzem a vazão útil para bem menos que a taxa nominal.
3. **Controle de congestionamento e janela:** com RTT alto, uma janela pequena limita a vazão (vazão ≤ janela / RTT).
4. **Perdas:** cada perda reduz a janela do TCP.
5. **Limites dos sistemas finais:** disco, processador, cifragem.

## Exemplo com janela

Janela TCP de 256 KB e RTT de 100 ms:

```text
vazão máxima ≈ 256 × 1024 × 8 bits / 0,1 s ≈ 21 Mbit/s
```

Mesmo num enlace de 1 Gbit/s, essa conexão não passa de cerca de 21 Mbit/s. A solução é uma janela maior — ver [Controle de fluxo e congestionamento](#learning/transport/controle-de-fluxo-e-congestionamento).

## Utilização

A **utilização** de um enlace é a fração do tempo (ou da capacidade) em uso: utilização = throughput ÷ capacidade. Utilização alta e sustentada faz as filas crescerem e o atraso aumentar bem antes de chegar a 100%.

::: lab performance

## Relação com cibersegurança

Picos de utilização inesperados podem indicar transferência não autorizada de dados ou ataque de negação de serviço. Conhecer o perfil normal de tráfego (linha de base) é o que permite perceber o anormal.

## Aplicação no NetAtlas

**Monitoramento** mede as taxas de recepção e transmissão das interfaces locais configuradas e calcula a utilização em relação à velocidade nominal do enlace; o **Painel** mostra a utilização mais recente.

## Perguntas de revisão

Q: Quanto tempo leva, no mínimo, para baixar 500 MB a 40 Mbit/s?
A: 500 × 8 = 4 000 Mbit; 4 000 ÷ 40 = 100 segundos.

Q: Qual a diferença entre throughput e goodput?
A: Throughput conta todos os bits que passaram, inclusive cabeçalhos e retransmissões; goodput conta só os dados úteis da aplicação.

Q: O plano de Internet é de 500 Mbit/s, mas o download não passa de 90 Mbit/s no notebook. Onde procurar o gargalo?
A: Nos enlaces locais (Wi-Fi, cabo, porta de 100 Mbit/s), no próprio computador e no servidor de origem, antes de culpar o provedor.
