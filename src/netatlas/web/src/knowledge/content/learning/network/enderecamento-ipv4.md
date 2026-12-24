---
title: Endereçamento IPv4 — máscaras, prefixos e endereços especiais
summary: Como um endereço IPv4 se divide em rede e host, máscaras e prefixos, endereço de rede e broadcast, endereços privados, loopback, link-local e blocos reservados.
order: 3
level: Iniciante
keywords:
  [
    endereço ip,
    ip address,
    máscara,
    mask,
    netmask,
    prefixo,
    prefix,
    rede,
    host,
    broadcast,
    privado,
    private,
    público,
    public,
    rfc 1918,
    loopback,
    127.0.0.1,
    link-local,
    169.254,
    reservado,
    documentação,
    cgnat,
    100.64,
    classes,
  ]
protocols: [ipv4, arp, dhcp]
labs: [subnetting, real-subnet]
tools: [ip-tools]
refs:
  [
    rfc791,
    rfc1918,
    rfc6890,
    rfc5737,
    rfc3927,
    rfc6598,
    rfc4632,
    iana-ipv4-special,
    kurose,
  ]
---

## Estrutura de um endereço

Um endereço IPv4 tem **32 bits**, escritos em quatro octetos decimais separados por pontos: `192.0.2.130`. Cada octeto vai de 0 a 255.

```text
192      .0        .2        .130
11000000  00000000  00000010  10000010
```

O endereço tem duas partes:

- **Parte de rede (prefixo):** identifica a sub-rede; é igual para todos os hosts dela.
- **Parte de host:** identifica a interface dentro da sub-rede.

Endereços pertencem a **interfaces**, não a computadores: um roteador com três interfaces tem três endereços.

## Máscara e prefixo

A **máscara** indica quais bits são de rede (1) e quais são de host (0). A notação **CIDR** escreve o mesmo com o número de bits de rede:

| Prefixo | Máscara         | Bits de host | Endereços  |
| ------- | --------------- | ------------ | ---------- |
| /8      | 255.0.0.0       | 24           | 16 777 216 |
| /16     | 255.255.0.0     | 16           | 65 536     |
| /24     | 255.255.255.0   | 8            | 256        |
| /26     | 255.255.255.192 | 6            | 64         |
| /30     | 255.255.255.252 | 2            | 4          |
| /32     | 255.255.255.255 | 0            | 1          |

## Endereço de rede, broadcast e hosts

Numa sub-rede, com os bits de host:

- **todos em 0:** endereço de rede (identifica a sub-rede);
- **todos em 1:** endereço de broadcast direcionado;
- **os demais:** endereços utilizáveis por hosts.

Exemplo: 192.0.2.130/26.

| Item              | Valor           |
| ----------------- | --------------- |
| Máscara           | 255.255.255.192 |
| Endereço de rede  | 192.0.2.128     |
| Broadcast         | 192.0.2.191     |
| Primeiro host     | 192.0.2.129     |
| Último host       | 192.0.2.190     |
| Hosts utilizáveis | 64 − 2 = 62     |

Exceções: num /31 (enlaces ponto a ponto) os dois endereços são usados por hosts, e um /32 identifica um único endereço.

::: lab subnetting

## Gateway padrão

O **gateway padrão** é o endereço do roteador na sub-rede, para onde vai todo tráfego destinado a outras redes. Precisa pertencer à mesma sub-rede do host. Por convenção, costuma ser o primeiro ou o último endereço utilizável, mas isso não é regra.

## Endereços privados e públicos

A RFC 1918 reserva três blocos para uso privado, que não são roteados na Internet:

| Bloco          | Faixa                         | Uso típico                 |
| -------------- | ----------------------------- | -------------------------- |
| 10.0.0.0/8     | 10.0.0.0 a 10.255.255.255     | Grandes redes corporativas |
| 172.16.0.0/12  | 172.16.0.0 a 172.31.255.255   | Redes médias               |
| 192.168.0.0/16 | 192.168.0.0 a 192.168.255.255 | Redes domésticas           |

Hosts com endereço privado acessam a Internet por meio de **NAT**. Endereços públicos são únicos no mundo e distribuídos pelos registros regionais.

## Outros blocos especiais

| Bloco                                         | Finalidade                                                         |
| --------------------------------------------- | ------------------------------------------------------------------ |
| 127.0.0.0/8                                   | **Loopback**: o próprio host (127.0.0.1); nunca sai para a rede    |
| 169.254.0.0/16                                | **Link-local**: autoconfiguração quando não há DHCP; não é roteado |
| 100.64.0.0/10                                 | Espaço compartilhado para NAT de operadora (CGNAT)                 |
| 0.0.0.0/8                                     | "Esta rede"; 0.0.0.0 como origem antes de ter endereço             |
| 224.0.0.0/4                                   | Multicast                                                          |
| 192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24 | **Documentação** (RFC 5737): exemplos em livros e manuais          |
| 255.255.255.255                               | Broadcast limitado                                                 |

Os exemplos desta área educacional usam blocos de documentação e, quando o assunto exige, blocos privados — nunca endereços reais.

## Classes: contexto histórico

Até 1993 os endereços eram divididos em classes fixas (A com /8, B com /16, C com /24). O esquema desperdiçava endereços e foi substituído pelo **CIDR**, que permite prefixos de qualquer tamanho. Ainda se ouve "classe C" como sinônimo informal de /24, mas o roteamento atual ignora classes.

## Relação com cibersegurança

- Endereços privados não são, por si sós, uma proteção: o que protege é a política de firewall.
- Pacotes vindos da Internet com origem privada ou de loopback são falsos e devem ser descartados na borda.
- Um host com 169.254.x.x indica falha de DHCP — às vezes, causada por um servidor DHCP falso ou por bloqueio.

## Aplicação no NetAtlas

**Sub-redes** calcula rede, máscara, broadcast, faixa de hosts e total de endereços com o motor do NetAtlas, sem gerar tráfego. O laboratório de subnetting permite conferir os cálculos bit a bit.

::: experiment subnet

## Perguntas de revisão

Q: Qual o endereço de rede e o broadcast de 198.51.100.77/27?
A: Rede 198.51.100.64 e broadcast 198.51.100.95.

Q: Quantos hosts utilizáveis há num /28?
A: 16 − 2 = 14.

Q: O que indica um endereço 169.254.x.x num computador?
A: Que ele se autoconfigurou com um endereço link-local, normalmente porque não obteve resposta do DHCP.
