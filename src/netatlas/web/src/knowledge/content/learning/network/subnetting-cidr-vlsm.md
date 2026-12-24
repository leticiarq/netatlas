---
title: Subnetting, CIDR e VLSM
summary: Como dividir um bloco de endereços em sub-redes, agregar rotas com CIDR e planejar sub-redes de tamanhos diferentes com VLSM, com exemplos resolvidos passo a passo.
order: 4
level: Intermediário
keywords:
  [
    subnetting,
    sub-rede,
    subnet,
    cidr,
    vlsm,
    máscara variável,
    agregação,
    supernetting,
    sumarização,
    prefixo,
    planejamento,
    endereçamento,
    bloco,
    tamanho do bloco,
  ]
protocols: [ipv4, ipv6]
labs: [subnetting, real-subnet]
tools: [ip-tools]
refs: [rfc4632, rfc1918, rfc5737, kurose, netacad-essentials]
---

## Por que dividir uma rede

Uma organização recebe ou escolhe um bloco de endereços, por exemplo 10.20.0.0/16. Usar esse bloco como uma única rede enorme seria ruim: um domínio de broadcast gigantesco, nenhuma separação entre setores e nenhum ponto natural para aplicar políticas de segurança. **Subnetting** é dividir o bloco em sub-redes menores, cada uma com seu prefixo.

## O princípio: emprestar bits de host

Aumentar o prefixo em n bits divide a rede em 2ⁿ sub-redes, cada uma com metade, um quarto, um oitavo... dos endereços.

| Bloco original | Novo prefixo | Bits emprestados | Sub-redes | Endereços por sub-rede |
| -------------- | ------------ | ---------------- | --------- | ---------------------- |
| /24            | /25          | 1                | 2         | 128                    |
| /24            | /26          | 2                | 4         | 64                     |
| /24            | /27          | 3                | 8         | 32                     |
| /24            | /28          | 4                | 16        | 16                     |

Hosts utilizáveis por sub-rede IPv4: 2^(bits de host) − 2 (rede e broadcast), exceto em /31 e /32.

## O atalho do tamanho do bloco

No octeto em que a máscara "corta", o **tamanho do bloco** é 256 menos o valor da máscara naquele octeto. As sub-redes começam em múltiplos desse tamanho.

Exemplo: 192.0.2.0/26 → máscara 255.255.255.192 → bloco 256 − 192 = 64.

| Sub-rede | Rede        | Primeiro host | Último host | Broadcast   |
| -------- | ----------- | ------------- | ----------- | ----------- |
| 1        | 192.0.2.0   | 192.0.2.1     | 192.0.2.62  | 192.0.2.63  |
| 2        | 192.0.2.64  | 192.0.2.65    | 192.0.2.126 | 192.0.2.127 |
| 3        | 192.0.2.128 | 192.0.2.129   | 192.0.2.190 | 192.0.2.191 |
| 4        | 192.0.2.192 | 192.0.2.193   | 192.0.2.254 | 192.0.2.255 |

## Exemplo resolvido: a que sub-rede pertence um endereço

Endereço 203.0.113.150/28.

1. /28 → máscara 255.255.255.240 → bloco 16 no 4º octeto.
2. Múltiplos de 16 até 150: ..., 128, 144, 160. 150 está entre 144 e 159.
3. Rede: 203.0.113.144; broadcast: 203.0.113.159; hosts: .145 a .158 (14 hosts).

Em binário, a operação é um **E lógico** entre o endereço e a máscara:

```text
150       = 1001 0110
máscara   = 1111 0000
rede      = 1001 0000 = 144
```

::: lab subnetting

## CIDR e agregação de rotas

O **CIDR** (Classless Inter-Domain Routing, RFC 4632) eliminou as classes: qualquer prefixo é válido. Isso também permite **agregar** várias redes contíguas numa única rota, diminuindo as tabelas de roteamento.

Exemplo: 198.51.100.0/26, 198.51.100.64/26, 198.51.100.128/26 e 198.51.100.192/26 podem ser anunciadas como uma única rota, 198.51.100.0/24. A agregação só é exata quando os blocos são contíguos e alinhados.

## VLSM: sub-redes de tamanhos diferentes

Com **VLSM** (Variable Length Subnet Masking), cada sub-rede recebe o tamanho de que precisa. Método:

1. Ordene as necessidades da maior para a menor.
2. Para cada uma, escolha o menor prefixo que comporte os hosts (lembrando dos 2 endereços reservados em IPv4).
3. Aloque a partir do primeiro endereço livre alinhado ao tamanho do bloco.

Exemplo com 192.0.2.0/24:

| Setor                   | Hosts necessários | Prefixo   | Sub-rede       | Faixa de hosts |
| ----------------------- | ----------------- | --------- | -------------- | -------------- |
| Vendas                  | 100               | /25 (126) | 192.0.2.0/25   | .1 a .126      |
| Engenharia              | 50                | /26 (62)  | 192.0.2.128/26 | .129 a .190    |
| Diretoria               | 20                | /27 (30)  | 192.0.2.192/27 | .193 a .222    |
| Enlace entre roteadores | 2                 | /30 (2)   | 192.0.2.224/30 | .225 a .226    |

Sobram 192.0.2.228 a 192.0.2.255 para crescimento.

## Boas práticas de planejamento

- Deixe folga: redes crescem.
- Agrupe sub-redes de um mesmo local em blocos agregáveis.
- Documente o plano: endereço, finalidade, gateway, VLAN.
- Não reutilize faixas que possam colidir com redes de parceiros ou VPNs.

## IPv6

Em IPv6 a prática recomendada é usar **/64** para cada sub-rede de hosts; o planejamento se faz nos bits entre o prefixo recebido (por exemplo /48) e o /64. Um /48 oferece 65 536 sub-redes /64.

## Relação com cibersegurança

Sub-redes são a base da **segmentação**: separar servidores, estações, convidados e dispositivos IoT permite aplicar regras de firewall entre eles e conter incidentes. Um plano de endereçamento claro também facilita reconhecer tráfego anômalo.

## Aplicação no NetAtlas

**Sub-redes** faz cálculos de sub-rede, classificação, CIDR e VLSM com o motor do NetAtlas, sem enviar tráfego. Compare os resultados com os seus cálculos manuais.

::: experiment subnet

## Perguntas de revisão

Q: Em quantas sub-redes /27 cabe um /24?
A: 8, porque são 3 bits emprestados (2³ = 8).

Q: A que sub-rede pertence 192.0.2.77/27?
A: 192.0.2.64/27, com broadcast 192.0.2.95.

Q: Que prefixo mínimo atende 60 hosts em IPv4?
A: /26, com 62 hosts utilizáveis.
