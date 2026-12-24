---
title: TTL, Hop Limit e traceroute
summary: Como o contador de saltos evita laços, como o traceroute o usa para revelar o caminho e como interpretar asteriscos, tempos que oscilam e caminhos assimétricos.
order: 8
level: Intermediário
keywords:
  [
    ttl,
    time to live,
    hop limit,
    traceroute,
    tracert,
    salto,
    hop,
    time exceeded,
    asterisco,
    caminho,
    path,
    rota,
    latência por salto,
    mtr,
  ]
protocols: [ipv4, ipv6, icmp, icmpv6, udp]
labs: [ttl, real-traceroute]
tools: [routes]
refs: [rfc791, rfc8200, rfc792, rfc4443, kurose]
---

## TTL e Hop Limit

Todo datagrama IPv4 tem um campo **TTL** (Time To Live) e todo pacote IPv6 tem o equivalente **Hop Limit**, ambos com 8 bits. Cada roteador que encaminha o pacote subtrai 1. Quando o valor chega a 0, o roteador:

1. descarta o pacote;
2. envia à origem uma mensagem **ICMP Time Exceeded** (ou ICMPv6 Time Exceeded), com o seu próprio endereço como remetente.

Função principal: impedir que pacotes presos num **laço de roteamento** circulem indefinidamente, consumindo banda.

::: lab ttl

## Como o traceroute descobre o caminho

O traceroute envia sondagens com TTL crescente:

1. TTL = 1: o primeiro roteador decrementa para 0, descarta e responde Time Exceeded. A origem descobre o 1º salto e mede o RTT até ele.
2. TTL = 2: a sondagem passa pelo 1º, expira no 2º. Descobre-se o 2º salto.
3. Repete-se até a sondagem chegar ao destino, que responde de outra forma, ou até um limite de saltos.

Cada salto costuma receber três sondagens, por isso aparecem três tempos por linha.

| Variante          | Sondagem                          | Resposta do destino   |
| ----------------- | --------------------------------- | --------------------- |
| Unix clássico     | UDP para portas altas improváveis | ICMP Port Unreachable |
| Windows (tracert) | ICMP Echo Request                 | ICMP Echo Reply       |
| TCP               | SYN para uma porta, como 443      | SYN-ACK ou RST        |

O NetAtlas usa a variante UDP.

## Lendo um traceroute

```text
 1  192.0.2.1       0.8 ms   0.7 ms   0.7 ms
 2  198.51.100.1    5.2 ms   5.0 ms   5.4 ms
 3  *               *        *
 4  203.0.113.9    21.3 ms  20.9 ms  48.7 ms
 5  203.0.113.80   22.0 ms  21.8 ms  22.1 ms
```

| Observação                                                 | Interpretação                                                                                                                               |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Linha com `*`                                              | O roteador não respondeu dentro do tempo — muitos limitam ou bloqueiam respostas ICMP. Se os saltos seguintes respondem, o caminho funciona |
| Tempo maior num salto intermediário e normal nos seguintes | Aquele roteador responde devagar a sondagens (baixa prioridade), sem afetar o tráfego que passa                                             |
| Aumento que persiste em todos os saltos seguintes          | Atraso real a partir daquele ponto: enlace longo ou congestionado                                                                           |
| Asteriscos até o fim                                       | O destino ou um filtro no caminho não responde; não prova que o destino está desligado                                                      |
| Endereços privados nos primeiros saltos                    | Rede local e, às vezes, NAT de operadora                                                                                                    |

## Limitações importantes

- **Caminho de ida apenas:** a resposta pode voltar por outro caminho (roteamento assimétrico), e os tempos incluem a volta.
- **Balanceamento de carga:** sondagens consecutivas podem seguir caminhos diferentes, misturando roteadores na mesma linha.
- **Túneis e MPLS** podem esconder roteadores intermediários.
- O endereço exibido é o da interface que respondeu, que pode não ser a de entrada.

## Inferindo distância pelo TTL recebido

Sistemas operacionais usam valores iniciais conhecidos (64, 128, 255). Uma resposta que chega com TTL 52 provavelmente partiu com 64 e passou por 12 roteadores. É apenas uma estimativa.

## Relação com cibersegurança

Traceroutes revelam a topologia interna de uma rede; por isso algumas organizações limitam respostas Time Exceeded na borda. Em contrapartida, ele é uma ferramenta essencial para diagnosticar desvios de rota e pontos de congestionamento.

## Aplicação no NetAtlas

**Rotas** executa um traceroute UDP limitado em saltos até um destino autorizado. A interpretação automática do resultado trata saltos sem resposta como inconclusivos, nunca como falha confirmada.

::: experiment traceroute

## Perguntas de revisão

Q: Por que o primeiro salto do traceroute usa TTL = 1?
A: Para que o pacote expire no primeiro roteador, que então responde com Time Exceeded e revela seu endereço.

Q: Uma linha cheia de asteriscos no meio do traceroute, com respostas nos saltos seguintes, indica falha?
A: Não. Aquele roteador apenas não respondeu às sondagens; o tráfego continuou passando.

Q: O traceroute mostra o caminho de volta?
A: Não. Mostra o caminho de ida; a volta pode ser diferente.
