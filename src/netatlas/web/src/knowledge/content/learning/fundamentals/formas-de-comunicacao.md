---
title: Unicast, broadcast, multicast e anycast
summary: Para quem uma mensagem é enviada — um destino, todos, um grupo ou o mais próximo de vários — e onde cada forma aparece em IPv4, IPv6 e Ethernet.
order: 7
level: Iniciante
keywords:
  [unicast, broadcast, multicast, anycast, difusão, grupo, endereço de destino]
protocols: [arp, dhcp, ndp, ipv6, dns]
labs: [arp, dhcp]
tools: [packets]
refs: [kurose, rfc4291, rfc1122, rfc9542, rfc6890]
---

## Definição

O **modo de comunicação** diz quantos receptores uma mensagem pretende alcançar. Ele é determinado pelo **endereço de destino** da mensagem — em Ethernet, pelo MAC; em IP, pelo endereço IP.

| Modo      | Destinatário                                                  | Analogia                                                               |
| --------- | ------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Unicast   | Um único host                                                 | Carta endereçada a uma pessoa                                          |
| Broadcast | Todos os hosts de um segmento                                 | Aviso no alto-falante de uma estação                                   |
| Multicast | Os hosts que se inscreveram num grupo                         | Lista de e-mails de um clube                                           |
| Anycast   | O mais próximo entre vários hosts que compartilham o endereço | Ligar para um número nacional e ser atendido pela central mais próxima |

## Unicast

É o caso comum: navegar na Web, baixar um arquivo, enviar um e-mail. Cada pacote tem um destino único, e switches e roteadores o encaminham só para lá.

## Broadcast

O destino é "todos". Em Ethernet, o MAC de broadcast é `ff:ff:ff:ff:ff:ff`; em IPv4, o endereço `255.255.255.255` (broadcast limitado) ou o último endereço da sub-rede (broadcast direcionado, por exemplo 192.0.2.255 em 192.0.2.0/24).

Usos típicos: o **ARP** pergunta "quem tem este IP?" para todos; o cliente **DHCP**, ainda sem endereço, procura servidores por broadcast.

Limites: roteadores não encaminham broadcast entre redes. Um **domínio de broadcast** é o conjunto de hosts que recebe o broadcast uns dos outros — tipicamente uma VLAN ou sub-rede. Domínios grandes desperdiçam processamento em todos os hosts.

## Multicast

O emissor envia uma única cópia para um endereço de grupo, e a rede a replica apenas onde há interessados. Em IPv4, a faixa `224.0.0.0/4`; em IPv6, endereços que começam com `ff`. Em Ethernet, o bit menos significativo do primeiro octeto do MAC indica endereço de grupo.

Exemplos: protocolos de roteamento como OSPF (224.0.0.5), descoberta de serviços na rede local e distribuição de vídeo em redes de operadoras.

## Anycast

Vários servidores em locais diferentes anunciam o **mesmo endereço**; o roteamento entrega cada pacote ao que estiver mais próximo segundo as métricas de rota. Não é um tipo especial de endereço: é uma forma de anunciar rotas. Servidores DNS raiz e muitas CDNs usam anycast para reduzir latência e absorver picos de tráfego.

## IPv6 não tem broadcast

O IPv6 eliminou o broadcast. O que o IPv4 fazia por broadcast passou a usar multicast, como o grupo de todos os nós (`ff02::1`) e os grupos de **nó solicitado**, usados pelo NDP para descobrir vizinhos sem incomodar todos os hosts. Ver [ARP e NDP](#learning/data-link/arp-e-ndp).

## Exemplo técnico

Numa rede 192.0.2.0/24, o host 192.0.2.10 quer falar com 192.0.2.20 e ainda não conhece seu MAC:

1. Envia uma requisição ARP com destino MAC `ff:ff:ff:ff:ff:ff` (broadcast).
2. Todos os hosts recebem; só 192.0.2.20 responde.
3. A resposta volta em unicast para 192.0.2.10.
4. A partir daí, toda a comunicação é unicast.

::: diagram sequence arp

## Relação com cibersegurança

- Broadcast e multicast alcançam todos os hosts do segmento; respostas forjadas (ARP spoofing, falsos anúncios de roteador IPv6) exploram essa confiança.
- Broadcast direcionado foi usado para amplificar ataques; roteadores modernos não o encaminham por padrão.
- Segmentar a rede reduz o alcance de mensagens de difusão.

## Aplicação no NetAtlas

Em **Análise de pacotes**, escolha o protocolo ARP num arquivo PCAP que você esteja autorizado a analisar: as requisições aparecem com destino `ff:ff:ff:ff:ff:ff` (broadcast) e as respostas, em unicast.

## Perguntas de revisão

Q: Por que o DHCP usa broadcast na primeira mensagem?
A: Porque o cliente ainda não tem endereço IP nem sabe qual é o servidor; precisa alcançar todos os hosts do segmento.

Q: O que substitui o broadcast em IPv6?
A: Endereços multicast, como o de todos os nós e os de nó solicitado.

Q: Anycast exige um tipo especial de endereço?
A: Não; é o mesmo endereço unicast anunciado por vários locais, e o roteamento escolhe o mais próximo.
