---
acronym: Ethernet
name: Ethernet (IEEE 802.3)
category: data-link
kind: Tecnologia de enlace e física padronizada pelo IEEE; o formato de quadro Ethernet II é o protocolo de enlace usado por IPv4 e IPv6
layer: Enlace (2) e física (1)
purpose: Entregar quadros entre interfaces ligadas ao mesmo enlace local, identificadas por endereços MAC.
transport: Não se aplica; transporta diretamente protocolos de rede identificados pelo EtherType
ports: Não usa portas (endereça interfaces por MAC)
header: ethernet
related: [arp, ndp, ipv4, ipv6]
refs: [ieee-8023, rfc894, rfc2464, rfc9542]
labs: [arp, encapsulation, vlan, real-discovery]
tools: [devices, packets]
articles:
  [
    data-link/ethernet,
    data-link/switches,
    data-link/acesso-ao-meio,
    data-link/deteccao-de-erros,
  ]
keywords: [ethernet, 802.3, quadro, frame, mac, ethertype, fcs, lan, cabo]
---

## Funcionamento

Cada interface tem um endereço MAC de 48 bits. O emissor monta um quadro com MAC de destino, MAC de origem, EtherType e payload, calcula o FCS (CRC-32) e o transmite. Switches aprendem em que porta está cada MAC e encaminham o quadro só para a porta do destino; o receptor verifica o FCS e entrega o payload ao protocolo indicado pelo EtherType. Quadros com FCS inválido são descartados silenciosamente.

Atualmente, quase todos os enlaces Ethernet são full-duplex entre a placa e o switch, sem colisões. O método CSMA/CD permanece no padrão por razões históricas e de compatibilidade.

## Tipos de quadro

| Destino                    | Significado                                            |
| -------------------------- | ------------------------------------------------------ |
| MAC individual             | Unicast: uma interface                                 |
| ff:ff:ff:ff:ff:ff          | Broadcast: todas as interfaces do domínio de broadcast |
| MAC de grupo (bit I/G = 1) | Multicast: interfaces inscritas no grupo               |

| EtherType | Protocolo transportado    |
| --------- | ------------------------- |
| 0x0800    | IPv4                      |
| 0x86DD    | IPv6                      |
| 0x0806    | ARP                       |
| 0x8100    | Indica tag de VLAN 802.1Q |

## Exemplo de comunicação

Um host 00:00:5e:00:53:10 envia um datagrama IPv4 ao gateway 00:00:5e:00:53:01: quadro com destino 00:00:5e:00:53:01, origem 00:00:5e:00:53:10, EtherType 0x0800, o datagrama como payload e o FCS. O switch encaminha pela porta onde aprendeu o MAC do gateway.

## Características de segurança

O Ethernet não autentica nem cifra quadros. MACs podem ser falsificados; a tabela do switch pode ser inundada para forçar o envio de quadros a todas as portas. Controles: limite de MACs por porta, autenticação de porta 802.1X, segmentação em VLANs e cifragem nas camadas superiores (ou MACsec, quando disponível).
