---
title: ICMP e ICMPv6 — mensagens de erro e diagnóstico
summary: Para que servem as mensagens ICMP, os tipos mais importantes, como funciona o ping, o papel ampliado do ICMPv6 e por que silêncio não significa equipamento desligado.
order: 7
level: Iniciante
keywords:
  [
    icmp,
    icmpv6,
    ping,
    echo request,
    echo reply,
    destination unreachable,
    time exceeded,
    redirect,
    packet too big,
    mensagem de erro,
    diagnóstico,
    rtt,
    perda,
  ]
protocols: [icmp, icmpv6, ipv4, ipv6, ndp]
labs: [ttl, real-icmp]
tools: [latency, diagnostics]
refs: [rfc792, rfc4443, rfc1122, kurose]
---

## Definição

O **ICMP** (Internet Control Message Protocol, RFC 792) é usado por hosts e roteadores para comunicar **erros** e **informações de diagnóstico** da camada de rede. Ele viaja dentro de datagramas IP (protocolo 1), mas faz parte da camada de rede — não é um protocolo de transporte e **não usa portas**.

O **ICMPv6** (RFC 4443) cumpre o mesmo papel no IPv6 (Next Header 58) e vai além: também carrega a descoberta de vizinhos (NDP) e os anúncios de roteador.

## Formato

Toda mensagem ICMP começa com três campos:

| Campo    | Bits | Função                       |
| -------- | ---- | ---------------------------- |
| Tipo     | 8    | Categoria da mensagem        |
| Código   | 8    | Detalhe dentro do tipo       |
| Checksum | 16   | Integridade da mensagem ICMP |

Mensagens de erro incluem o início do datagrama que causou o problema (cabeçalho IP e os primeiros bytes seguintes), para que a origem saiba a qual conexão o erro se refere.

::: diagram header icmp

## Tipos mais importantes

| ICMPv4 (tipo) | ICMPv6 (tipo) | Mensagem                                     | Quando aparece                                        |
| ------------- | ------------- | -------------------------------------------- | ----------------------------------------------------- |
| 8 / 0         | 128 / 129     | Echo Request / Echo Reply                    | Ping                                                  |
| 3             | 1             | Destination Unreachable                      | Rede, host ou porta inalcançável; proibido por filtro |
| 3 código 4    | 2             | Fragmentation Needed / Packet Too Big        | Datagrama maior que a MTU com DF                      |
| 11            | 3             | Time Exceeded                                | TTL ou Hop Limit chegou a zero                        |
| 5             | 137           | Redirect                                     | Roteador indica um próximo salto melhor               |
| —             | 133 a 136     | Router/Neighbor Solicitation e Advertisement | NDP, só no IPv6                                       |

## Como o ping funciona

1. A origem envia um **Echo Request** com um identificador, um número de sequência e dados.
2. O destino responde com um **Echo Reply** com os mesmos campos.
3. A origem mede o tempo entre envio e resposta: o **RTT**.
4. Repetindo várias vezes, calcula mínimo, média, máximo, variação (jitter) e perda.

::: experiment icmp

## Interpretando a ausência de resposta

Muitos sistemas e firewalls **descartam Echo Requests de propósito**. Portanto:

| Observação                             | Conclusão possível                                                                                | Conclusão errada                |
| -------------------------------------- | ------------------------------------------------------------------------------------------------- | ------------------------------- |
| Ping responde                          | O host está ativo e o caminho funciona para ICMP                                                  | "Todos os serviços estão no ar" |
| Ping não responde                      | ICMP pode estar filtrado, o host pode estar inativo ou o caminho, interrompido — **inconclusivo** | "O equipamento está desligado"  |
| Destination Unreachable de um roteador | Aquele roteador não tem rota ou um filtro bloqueou                                                | "O destino não existe"          |

Para confirmar se um serviço está ativo, teste o próprio serviço — por exemplo, uma conexão TCP à porta dele.

## Não bloqueie todo o ICMP

Bloquear todas as mensagens ICMP parece prudente, mas quebra a descoberta de Path MTU e dificulta diagnósticos. No IPv6, bloquear ICMPv6 quebra a própria rede, pois NDP e autoconfiguração dependem dele. A recomendação é filtrar com critério: permitir os tipos de erro essenciais e limitar a taxa de Echo.

## Relação com cibersegurança

- Ping sweeps (pings para muitos endereços) são usados para mapear redes; a ausência de resposta não esconde hosts que respondem a outros protocolos.
- Inundações de ICMP são uma forma simples de negação de serviço; limitar a taxa ajuda.
- Redirects ICMP podem desviar tráfego e costumam ser ignorados por hosts modernos.

## Aplicação no NetAtlas

**Latência e perda** envia Echo Requests a um destino autorizado e mostra RTT mínimo, médio e máximo, variação e perda. **Conectividade** usa ICMP e outros testes; o NetAtlas nunca afirma que um equipamento está desligado apenas porque o ICMP não teve resposta.

## Perguntas de revisão

Q: O ICMP usa portas?
A: Não. Ele é transportado diretamente pelo IP e identifica mensagens por tipo e código.

Q: Que mensagem um roteador envia quando o TTL chega a zero?
A: ICMP Time Exceeded (tipo 11 no IPv4, tipo 3 no ICMPv6).

Q: Um servidor não responde ao ping. Ele está desligado?
A: Não é possível concluir. O ICMP pode estar filtrado; é preciso testar o serviço diretamente.
