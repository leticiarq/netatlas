---
title: IPv6 — endereços, cabeçalho e autoconfiguração
summary: Por que o IPv6 existe, notação e tipos de endereço, o cabeçalho simplificado, Hop Limit, extensões, SLAAC e convivência com o IPv4.
order: 5
level: Intermediário
keywords:
  [
    ipv6,
    endereço ipv6,
    128 bits,
    notação,
    abreviação,
    prefixo,
    /64,
    global unicast,
    link-local,
    fe80,
    ula,
    fc00,
    multicast,
    ff02,
    loopback,
    ::1,
    hop limit,
    next header,
    flow label,
    slaac,
    eui-64,
    pilha dupla,
    dual stack,
  ]
protocols: [ipv6, icmpv6, ndp, dhcp]
labs: [subnetting, real-subnet]
tools: [ip-tools, dashboard]
refs:
  [
    rfc8200,
    rfc4291,
    rfc4862,
    rfc4861,
    rfc3849,
    rfc9915,
    ipv6br,
    iana-ipv6-special,
  ]
---

## Por que IPv6

O IPv4 oferece cerca de 4,3 bilhões de endereços — menos que o número de dispositivos conectados. Os blocos livres dos registros regionais se esgotaram na década de 2010, e a Internet passou a depender de NAT em larga escala. O **IPv6** usa endereços de **128 bits**, um espaço tão grande que permite endereços globais para todos os dispositivos.

## Notação

Oito grupos de 16 bits em hexadecimal, separados por dois-pontos:

```text
2001:0db8:0000:0000:0000:ff00:0042:8329
```

Regras de abreviação (RFC 5952 recomenda a forma mais curta):

1. Zeros à esquerda de cada grupo podem ser omitidos: `0db8` → `db8`.
2. Uma única sequência de grupos zerados pode ser substituída por `::`.

Resultado: `2001:db8::ff00:42:8329`. O bloco `2001:db8::/32` é reservado para documentação.

## Estrutura de um endereço unicast global

| Parte                        | Bits típicos | Função                                |
| ---------------------------- | ------------ | ------------------------------------- |
| Prefixo de roteamento global | 48           | Atribuído pelo provedor à organização |
| ID de sub-rede               | 16           | Escolhido pela organização            |
| ID de interface              | 64           | Identifica a interface na sub-rede    |

Sub-redes de hosts usam **/64**. Num /64 cabem 2⁶⁴ endereços: não há o problema de "faltar endereço" dentro de uma sub-rede.

## Tipos de endereço

| Tipo               | Prefixo   | Uso                                                |
| ------------------ | --------- | -------------------------------------------------- |
| Unicast global     | 2000::/3  | Roteável na Internet                               |
| Link-local         | fe80::/10 | Obrigatório em toda interface; válido só no enlace |
| Unique local (ULA) | fc00::/7  | Uso interno, semelhante aos privados do IPv4       |
| Multicast          | ff00::/8  | Grupos; substitui o broadcast                      |
| Loopback           | ::1/128   | O próprio host                                     |
| Não especificado   | ::/128    | Origem antes de ter endereço                       |

**Não existe broadcast em IPv6.** Funções antes feitas por broadcast usam multicast, como `ff02::1` (todos os nós do enlace) e `ff02::2` (todos os roteadores).

## Cabeçalho

::: diagram header ipv6

O cabeçalho fixo tem 40 bytes e é mais simples que o do IPv4:

| Campo                | Bits      | Função                                                               |
| -------------------- | --------- | -------------------------------------------------------------------- |
| Versão               | 4         | Sempre 6                                                             |
| Classe de tráfego    | 8         | DSCP e ECN, como no IPv4                                             |
| Rótulo de fluxo      | 20        | Identifica pacotes de um mesmo fluxo                                 |
| Comprimento da carga | 16        | Tamanho após o cabeçalho fixo                                        |
| Next Header          | 8         | Próximo cabeçalho: extensão ou transporte (6 TCP, 17 UDP, 58 ICMPv6) |
| Hop Limit            | 8         | Equivalente ao TTL                                                   |
| Origem e destino     | 128 + 128 | Endereços                                                            |

O que saiu em relação ao IPv4: **checksum do cabeçalho** (o enlace e o transporte já verificam erros) e **fragmentação nos roteadores** (só a origem fragmenta, usando um cabeçalho de extensão). Opções viraram **cabeçalhos de extensão** encadeados pelo Next Header.

## Autoconfiguração

Um host IPv6 obtém configuração de três formas, combináveis:

1. **Link-local** formado sozinho ao ativar a interface.
2. **SLAAC** (RFC 4862): o roteador anuncia o prefixo (Router Advertisement, via ICMPv6) e o host forma o próprio endereço, com ID de interface aleatório ou derivado.
3. **DHCPv6** (RFC 9915): servidor entrega endereços e/ou opções como DNS.

Antes de usar um endereço, o host verifica se ele já existe no enlace (detecção de endereço duplicado, parte do NDP).

## Convivência com o IPv4

- **Pilha dupla (dual stack):** hosts e redes falam IPv4 e IPv6 ao mesmo tempo; a forma mais comum.
- **Túneis:** IPv6 encapsulado em IPv4 para atravessar trechos sem suporte.
- **Tradução (NAT64/DNS64):** redes só IPv6 acessando serviços só IPv4.

Quando um nome tem registros A e AAAA, os sistemas costumam preferir IPv6 e recorrer ao IPv4 se ele falhar.

## Relação com cibersegurança

- Endereços globais não significam exposição: a proteção vem do firewall, que deve ter política equivalente para IPv4 e IPv6.
- Redes "só IPv4" podem ter IPv6 ativo sem que ninguém perceba; anúncios de roteador falsos podem desviar tráfego (mitigação: RA Guard).
- IDs de interface aleatórios e temporários protegem a privacidade.

## Aplicação no NetAtlas

**Sub-redes** calcula prefixos IPv6 e mostra o primeiro e o último endereço. O **Painel** lista as interfaces locais com seus endereços IPv6, inclusive os link-local `fe80::`.

## Perguntas de revisão

Q: Como fica abreviado 2001:0db8:0000:0000:0001:0000:0000:0001?
A: 2001:db8::1:0:0:1 (só uma sequência de zeros pode virar ::; escolhe-se a primeira entre as de mesmo tamanho).

Q: O que substitui o broadcast em IPv6?
A: Endereços multicast, como ff02::1 para todos os nós do enlace.

Q: Roteadores IPv6 fragmentam pacotes?
A: Não. Apenas a origem fragmenta; roteadores enviam ICMPv6 Packet Too Big.
