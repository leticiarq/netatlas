---
title: Jitter e perda de pacotes
summary: O que são variação de atraso e perda, como medi-las, por que afetam voz, vídeo e TCP de formas diferentes e como interpretar medições com cautela.
order: 3
level: Intermediário
keywords:
  [
    jitter,
    variação de atraso,
    delay variation,
    pdv,
    ipdv,
    perda de pacotes,
    packet loss,
    buffer de reprodução,
    playout buffer,
    voip,
    chamada,
    congestionamento,
    rate limiting,
    icmp,
  ]
protocols: [icmp, udp, tcp]
labs: [performance, tcp-udp, real-latency]
tools: [latency, monitoring]
refs: [rfc3393, rfc3550, kurose, rfc792]
---

## Jitter

**Jitter** é a **variação do atraso** entre pacotes de um mesmo fluxo. Se pacotes enviados a cada 20 ms chegam com intervalos de 18, 25, 19 e 31 ms, há jitter. A causa principal são as filas, cujo tamanho muda a cada instante.

Há várias formas de medir:

| Medida                                     | Como se calcula                                                           |
| ------------------------------------------ | ------------------------------------------------------------------------- |
| Variação entre pacotes consecutivos (IPDV) | Diferença entre os atrasos de pacotes vizinhos (RFC 3393)                 |
| Estimativa suavizada do RTP                | Média móvel das variações, usada por aplicações de voz e vídeo (RFC 3550) |
| Dispersão de uma série de RTTs             | Desvio padrão ou diferença entre máximo e mínimo                          |

Valores de jitter só são comparáveis quando se sabe qual método foi usado.

### Exemplo

RTTs medidos: 20, 22, 21, 35 e 23 ms. Diferenças entre consecutivos: 2, 1, 14, 12. Média dessas diferenças: 7,25 ms. Uma única amostra alta (35 ms) elevou bastante o jitter.

## Por que o jitter importa

Aplicações de tempo real precisam reproduzir o áudio num ritmo constante. Elas usam um **buffer de reprodução**: atrasam a reprodução um pouco para absorver a variação.

- Buffer pequeno: menos atraso, mas pacotes atrasados chegam tarde demais e são descartados (falhas no áudio).
- Buffer grande: tolera mais jitter, mas aumenta o atraso da conversa.

Para voz, atrasos de ponta a ponta acima de cerca de 150 ms começam a atrapalhar a conversa.

## Perda de pacotes

Pacotes se perdem principalmente por:

1. **Fila cheia** num roteador ou switch (congestionamento) — a causa mais comum.
2. **Erros de transmissão** detectados pelo CRC, comuns em rádio com sinal ruim.
3. **Políticas:** filtros e limitação de taxa descartam deliberadamente.

```text
perda (%) = (enviados − recebidos) / enviados × 100
```

## Efeitos por tipo de aplicação

| Aplicação                 | Efeito da perda                                                                   | Efeito do jitter                   |
| ------------------------- | --------------------------------------------------------------------------------- | ---------------------------------- |
| Transferência TCP         | Retransmissões e redução da janela; vazão cai muito com poucos por cento de perda | Pouco efeito direto                |
| Voz e vídeo em tempo real | Cortes e artefatos; compensação parcial por ocultação                             | Exige buffer maior ou causa cortes |
| Jogos                     | Movimentos "teletransportados"                                                    | Sensação de atraso irregular       |
| DNS                       | Consulta reenviada após timeout: segundos de espera                               | Pouco efeito                       |

## Medindo com cautela

Medições com ICMP têm limitações:

- Roteadores e hosts frequentemente **limitam a taxa** de respostas ICMP ou as tratam com baixa prioridade. Uma perda de ICMP pode não refletir perda no tráfego real.
- Poucas amostras dão estimativas imprecisas: 1 perda em 10 pacotes é "10%", mas pode ser acaso.
- 100% de perda de ICMP é **inconclusivo** quanto ao estado do host: o ICMP pode estar filtrado.

Medições repetidas em horários diferentes e com outros protocolos (por exemplo, tempo de conexão TCP) dão uma imagem mais confiável.

::: lab tcp-udp

## Relação com cibersegurança

Perda e jitter repentinos num enlace podem ser sintomas de ataque de negação de serviço ou de equipamento comprometido desviando tráfego. Também podem ser causados por políticas legítimas de limitação de taxa — investigue antes de concluir.

## Aplicação no NetAtlas

**Latência e perda** envia uma série de Echo Requests a um destino autorizado e mostra a perda e a variação de atraso. **Monitoramento** guarda amostras de ciclos executados sob demanda, permitindo comparar horários.

::: experiment latency

## Perguntas de revisão

Q: Foram enviados 50 pacotes e recebidos 47. Qual a perda?
A: 3 / 50 = 6%.

Q: Por que aplicações de voz usam buffer de reprodução?
A: Para absorver o jitter, reproduzindo o áudio num ritmo constante apesar das chegadas irregulares.

Q: Perda de 100% no ping prova que o servidor está fora do ar?
A: Não. O ICMP pode estar filtrado ou com taxa limitada; é preciso testar o serviço diretamente.
