---
acronym: IPv4
name: Internet Protocol versão 4
category: network
kind: Protocolo da camada de rede; serviço de datagramas de melhor esforço
layer: Rede (3)
purpose: Endereçar hosts com 32 bits e encaminhar datagramas entre redes, salto a salto, sem garantias de entrega.
transport: Transportado diretamente pelo enlace (EtherType 0x0800); carrega TCP, UDP, ICMP e outros, indicados no campo Protocolo
ports: Não usa portas (portas pertencem ao TCP e ao UDP)
header: ipv4
related: [icmp, tcp, udp, arp, ipv6, dhcp]
refs: [rfc791, rfc1918, rfc6890, rfc4632, rfc2474, rfc3168]
labs: [subnetting, ttl, encapsulation, real-subnet]
tools: [ip-tools, routes, packets]
articles:
  [
    network/ipv4,
    network/enderecamento-ipv4,
    network/subnetting-cidr-vlsm,
    network/mtu-e-fragmentacao,
    network/camada-de-rede,
  ]
keywords:
  [
    ipv4,
    ip,
    internet protocol,
    datagrama,
    endereço,
    ttl,
    fragmentação,
    checksum,
    cidr,
    máscara,
  ]
---

## Funcionamento

Cada datagrama carrega os endereços de origem e de destino. Hosts e roteadores consultam suas tabelas de rotas pelo maior prefixo correspondente e encaminham o datagrama ao próximo salto. A cada salto, o roteador verifica o checksum do cabeçalho, decrementa o TTL (descartando ao chegar a zero) e recalcula o checksum. Se o datagrama não couber na MTU do próximo enlace, pode ser fragmentado, a menos que tenha a flag DF.

O IPv4 não garante entrega, ordem nem prazo; essas garantias, quando necessárias, vêm do transporte ou da aplicação.

## Tipos de datagramas

| Destino               | Exemplo                     | Significado                                     |
| --------------------- | --------------------------- | ----------------------------------------------- |
| Unicast               | 198.51.100.20               | Um host                                         |
| Broadcast limitado    | 255.255.255.255             | Todos do enlace local; não atravessa roteadores |
| Broadcast direcionado | 192.0.2.255 em 192.0.2.0/24 | Todos de uma sub-rede; normalmente bloqueado    |
| Multicast             | 224.0.0.0/4                 | Membros de um grupo                             |

## Exemplo de comunicação

Um host 192.0.2.10/24 envia a 203.0.113.80: como o destino está fora da sub-rede, o datagrama vai ao gateway 192.0.2.1 (cujo MAC é obtido por ARP), com TTL 64 e Protocolo 6 (TCP). Cada roteador do caminho reduz o TTL e o encaminha até a rede de 203.0.113.80.

## Características de segurança

O endereço de origem não é autenticado e pode ser forjado. O IPv4 não cifra nada; confidencialidade vem de IPsec, TLS ou outras camadas. Na borda das redes, devem ser descartados pacotes vindos de fora com origem privada, de loopback ou da própria rede interna. Fragmentos anômalos podem ser usados para evadir filtros.
