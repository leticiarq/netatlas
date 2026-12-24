---
acronym: NDP
name: Neighbor Discovery Protocol
category: network
kind: Conjunto de mensagens ICMPv6 para descoberta de vizinhos e roteadores no IPv6
layer: Rede (3), com função de ligação ao enlace
purpose: Resolver endereços IPv6 em MAC, descobrir roteadores e prefixos, detectar endereços duplicados e verificar alcançabilidade de vizinhos.
transport: Mensagens ICMPv6 (Next Header 58) sobre IPv6, com Hop Limit 255
ports: Não usa portas
related: [icmpv6, ipv6, arp, dhcp]
refs: [rfc4861, rfc4862, rfc6105, rfc3971]
labs: [arp, real-discovery]
tools: [devices]
articles: [data-link/arp-e-ndp, network/ipv6]
keywords:
  [
    ndp,
    neighbor discovery,
    vizinhos,
    router advertisement,
    ra,
    neighbor solicitation,
    slaac,
    dad,
    ipv6,
  ]
---

## Funcionamento

O NDP substitui o ARP e reúne funções que no IPv4 ficavam em protocolos diferentes. Para resolver um endereço, o host envia um Neighbor Solicitation ao endereço multicast de nó solicitado do alvo, de modo que só uma fração dos hosts precisa processar a mensagem. Roteadores anunciam periodicamente prefixos e parâmetros em Router Advertisements, base da autoconfiguração SLAAC.

As mensagens são enviadas com Hop Limit 255, e o receptor rejeita as que chegam com valor menor: isso garante que vieram do próprio enlace e não de fora dele.

## Tipos de mensagens

| Tipo ICMPv6 | Mensagem               | Função                                                                   |
| ----------- | ---------------------- | ------------------------------------------------------------------------ |
| 133         | Router Solicitation    | Host pede anúncio aos roteadores                                         |
| 134         | Router Advertisement   | Roteador anuncia prefixos, gateway e parâmetros                          |
| 135         | Neighbor Solicitation  | Pergunta pelo MAC de um endereço; também usada na detecção de duplicados |
| 136         | Neighbor Advertisement | Resposta com o MAC                                                       |
| 137         | Redirect               | Indica um próximo salto melhor                                           |

## Exemplo de comunicação

```text
2001:db8::10 -> ff02::1:ff00:1  NS: quem tem 2001:db8::1?
2001:db8::1  -> 2001:db8::10    NA: 2001:db8::1 está em 00:00:5e:00:53:01
```

## Características de segurança

Como o ARP, o NDP confia em quem responde. Router Advertisements falsos podem desviar o tráfego de toda a rede, inclusive em redes que "não usam IPv6" mas têm IPv6 ativo nos hosts. Mitigações: RA Guard nos switches (RFC 6105), SEND (RFC 3971) onde disponível e monitoramento de anúncios inesperados.
