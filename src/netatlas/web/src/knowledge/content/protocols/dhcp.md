---
acronym: DHCP
name: Dynamic Host Configuration Protocol
category: application
kind: Protocolo da camada de aplicação para configuração automática de hosts
layer: Aplicação (7), a serviço da camada de rede
purpose: Atribuir automaticamente endereço IP, máscara, gateway, servidores DNS e outros parâmetros, por concessões com prazo.
transport: UDP
ports: 67 (servidor) e 68 (cliente) para DHCPv4, por convenção; 546 e 547 para DHCPv6
sequence: dhcp
related: [udp, ipv4, ipv6, arp, ndp, dns]
refs: [rfc2131, rfc2132, rfc9915, rfc3927, rfc5227]
labs: [dhcp]
tools: [dashboard, devices]
articles: [application/dhcp, network/enderecamento-ipv4, network/ipv6]
keywords:
  [
    dhcp,
    dora,
    discover,
    offer,
    request,
    ack,
    concessão,
    lease,
    escopo,
    relay,
    dhcpv6,
    apipa,
    snooping,
  ]
---

## Funcionamento

Um cliente sem endereço envia DHCPDISCOVER em broadcast. Servidores respondem com DHCPOFFER; o cliente escolhe uma oferta com DHCPREQUEST, também em broadcast, e o servidor confirma com DHCPACK. O cliente renova a concessão a 50% do prazo (T1) com o mesmo servidor e, se não conseguir, a 87,5% (T2) com qualquer servidor. Em redes com várias sub-redes, agentes relay nos roteadores encaminham as mensagens a um servidor central.

## Tipos de mensagens

| Mensagem  | Função                                        |
| --------- | --------------------------------------------- |
| DISCOVER  | Cliente procura servidores                    |
| OFFER     | Servidor oferece configuração                 |
| REQUEST   | Cliente aceita uma oferta ou pede renovação   |
| ACK / NAK | Servidor confirma ou recusa                   |
| DECLINE   | Cliente informa que o endereço já está em uso |
| RELEASE   | Cliente devolve o endereço                    |
| INFORM    | Cliente com IP fixo pede apenas parâmetros    |

## Exemplo de comunicação

```text
0.0.0.0:68 -> 255.255.255.255:67    DISCOVER  MAC 00:00:5e:00:53:10
192.0.2.1:67 -> 255.255.255.255:68  OFFER     192.0.2.50/24 gw 192.0.2.1 lease 8h
0.0.0.0:68 -> 255.255.255.255:67    REQUEST   192.0.2.50 (servidor 192.0.2.1)
192.0.2.1:67 -> 255.255.255.255:68  ACK       192.0.2.50
```

## Características de segurança

O DHCP não autentica servidores: um servidor falso pode indicar gateway ou DNS maliciosos, e um atacante pode esgotar o escopo pedindo endereços com MACs inventados. Controles: DHCP snooping em switches, limite de MACs por porta e monitoramento de servidores DHCP não autorizados.
