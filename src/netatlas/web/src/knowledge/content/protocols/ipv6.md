---
acronym: IPv6
name: Internet Protocol versão 6
category: network
kind: Protocolo da camada de rede; sucessor do IPv4
layer: Rede (3)
purpose: Endereçar hosts com 128 bits e encaminhar pacotes entre redes, com cabeçalho fixo simplificado e autoconfiguração.
transport: Transportado diretamente pelo enlace (EtherType 0x86DD); o campo Next Header indica TCP, UDP, ICMPv6 ou cabeçalhos de extensão
ports: Não usa portas (portas pertencem ao TCP e ao UDP)
header: ipv6
related: [icmpv6, ndp, tcp, udp, ipv4, dhcp]
refs: [rfc8200, rfc4291, rfc4862, rfc3849, rfc8201, rfc9915]
labs: [subnetting, ttl, real-subnet]
tools: [ip-tools, routes, dashboard]
articles: [network/ipv6, network/mtu-e-fragmentacao, network/camada-de-rede]
keywords:
  [
    ipv6,
    endereço ipv6,
    128 bits,
    hop limit,
    next header,
    slaac,
    link-local,
    fe80,
    multicast,
    dual stack,
  ]
---

## Funcionamento

O IPv6 encaminha pacotes como o IPv4, mas com cabeçalho fixo de 40 bytes, sem checksum e sem fragmentação nos roteadores: se o pacote não couber, o roteador o descarta e envia ICMPv6 Packet Too Big; só a origem fragmenta. O Hop Limit cumpre o papel do TTL. Funcionalidades opcionais ficam em cabeçalhos de extensão encadeados pelo campo Next Header.

Toda interface tem um endereço link-local (fe80::/10) e normalmente obtém endereços globais por SLAAC, DHCPv6 ou ambos. Não existe broadcast; usa-se multicast.

## Tipos de endereço

| Tipo           | Prefixo   | Uso                                 |
| -------------- | --------- | ----------------------------------- |
| Unicast global | 2000::/3  | Roteável na Internet                |
| Link-local     | fe80::/10 | Só no enlace; usado pelo NDP        |
| Unique local   | fc00::/7  | Uso interno                         |
| Multicast      | ff00::/8  | Grupos, como ff02::1 (todos os nós) |
| Loopback       | ::1       | O próprio host                      |

## Exemplo de comunicação

Um host 2001:db8:10::25/64 recebe por Router Advertisement o prefixo e o gateway fe80::1. Para alcançar 2001:db8:20::80, resolve o MAC do gateway por NDP e envia o pacote com Next Header 6 (TCP) e Hop Limit 64.

## Características de segurança

As mesmas questões do IPv4 (origem forjável, ausência de cifragem) se aplicam, e o firewall precisa de política equivalente para IPv6. Anúncios de roteador falsos e cabeçalhos de extensão encadeados exigem atenção de filtros e sensores. Endereços de interface aleatórios e temporários reduzem o rastreamento de dispositivos.
