---
title: ARP e NDP — de endereço IP a endereço MAC
summary: Como um host descobre o MAC de um vizinho ou do gateway, a tabela ARP, ARP gratuito, o NDP do IPv6 e os riscos de falsificação.
order: 3
level: Intermediário
keywords:
  [
    arp,
    address resolution protocol,
    ndp,
    neighbor discovery,
    tabela arp,
    arp cache,
    cache de vizinhos,
    neighbor cache,
    arp request,
    arp reply,
    arp gratuito,
    gratuitous arp,
    neighbor solicitation,
    neighbor advertisement,
    router advertisement,
    arp spoofing,
    envenenamento,
  ]
protocols: [arp, ndp, ethernet, ipv4, ipv6, icmpv6]
labs: [arp, real-discovery]
tools: [devices]
refs: [rfc826, rfc4861, rfc5227, rfc3971, rfc6105, kurose]
---

## O problema

Para enviar um datagrama IP por Ethernet, o host precisa do **MAC** do próximo nó no enlace. Ele conhece apenas o IP do destino (ou do gateway). É preciso traduzir IP em MAC, mas somente para vizinhos do mesmo enlace.

- No IPv4, quem faz isso é o **ARP** (RFC 826).
- No IPv6, é o **NDP** (Neighbor Discovery, RFC 4861), que usa mensagens ICMPv6.

## Como o ARP funciona

::: diagram sequence arp

1. O host consulta sua **tabela ARP**. Se o IP estiver lá, usa o MAC guardado.
2. Se não estiver, envia um **ARP Request** em broadcast: "Quem tem 192.0.2.20? Responda a 192.0.2.10".
3. O dono do IP responde com um **ARP Reply** em unicast: "192.0.2.20 está em 00:00:5e:00:53:20".
4. O host guarda a associação na tabela, com validade limitada, e envia o quadro.

O ARP é encapsulado diretamente em Ethernet (EtherType 0x0806), sem IP: está entre as camadas de enlace e de rede e **não usa portas**.

::: diagram header arp

## Destino em outra rede

O ARP nunca procura o MAC de um host remoto. Se o destino está fora da sub-rede, o host faz ARP para o **gateway padrão** e envia o quadro ao roteador, com o IP de destino final no cabeçalho IP.

::: lab arp

## ARP gratuito

Um host pode enviar um ARP anunciando o próprio endereço sem que ninguém pergunte:

- ao ligar, para detectar se outro host já usa o mesmo IP (RFC 5227);
- ao trocar de placa ou em sistemas de alta disponibilidade, para atualizar as tabelas dos vizinhos rapidamente.

## NDP no IPv6

O NDP substitui o ARP e reúne outras funções:

| Mensagem ICMPv6                       | Função                                                         |
| ------------------------------------- | -------------------------------------------------------------- |
| Neighbor Solicitation / Advertisement | Resolver endereço (como o ARP) e detectar endereços duplicados |
| Router Solicitation / Advertisement   | Descobrir roteadores e prefixos (base do SLAAC)                |
| Redirect                              | Indicar um próximo salto melhor                                |

Em vez de broadcast, a solicitação vai a um endereço multicast de **nó solicitado**, derivado dos últimos 24 bits do endereço procurado — só uma fração dos hosts a processa.

## A tabela de vizinhos

Os sistemas operacionais mostram essa tabela com comandos como `ip neigh` (Linux) ou `arp -a`. Cada entrada tem estado: alcançável, obsoleta, incompleta. Entradas expiram para acompanhar mudanças.

## Relação com cibersegurança

O ARP **não tem autenticação**: qualquer host pode responder ou anunciar qualquer associação. No **envenenamento de ARP** (ARP spoofing), um atacante no mesmo enlace anuncia que o IP do gateway pertence ao seu MAC e passa a receber o tráfego das vítimas — base de ataques de interceptação (man-in-the-middle).

Defesas:

- **Inspeção dinâmica de ARP** em switches, validando respostas contra as concessões DHCP registradas.
- Segmentar a rede em VLANs menores.
- Usar criptografia fim a fim (TLS, SSH, VPN), que protege o conteúdo mesmo se o tráfego for desviado.
- No IPv6, **RA Guard** (RFC 6105) e, onde disponível, SEND (RFC 3971).

Um alerta de "MAC do gateway mudou" merece investigação, mas pode ter causa legítima, como troca de equipamento.

## Aplicação no NetAtlas

**Dispositivos** é construído a partir do cache de vizinhos (ARP/NDP) do servidor: cada linha é uma associação IP/MAC observada. Por isso só aparecem vizinhos do mesmo enlace que trocaram tráfego recentemente com o servidor, e um cache vazio não prova que a rede está vazia.

::: experiment discovery

## Perguntas de revisão

Q: Por que o ARP Request é enviado em broadcast e o Reply em unicast?
A: Quem pergunta não sabe o MAC do destino; quem responde já sabe o MAC de quem perguntou, que veio no pedido.

Q: Para alcançar 198.51.100.7 a partir de 192.0.2.10/24, de quem o host pede o MAC?
A: Do gateway padrão, porque o destino está em outra rede.

Q: Por que o ARP spoofing é possível?
A: Porque o ARP não autentica respostas; os hosts aceitam associações IP/MAC de qualquer remetente.
