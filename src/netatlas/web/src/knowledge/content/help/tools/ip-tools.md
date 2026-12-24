---
title: Sub-redes
summary: Calculadora de sub-rede, classificação de endereços, agregação e subdivisão CIDR e planejamento VLSM, sem tráfego de rede.
order: 12
tool: ip-tools
keywords:
  [
    sub-rede,
    subnetting,
    cidr,
    vlsm,
    máscara,
    prefixo,
    calculadora,
    broadcast,
    ipv4,
    ipv6,
  ]
articles:
  [network/subnetting-cidr-vlsm, network/enderecamento-ipv4, network/ipv6]
labs: [subnetting, real-subnet]
tools: [history]
---

## Para que serve

Faz cálculos de endereçamento IPv4 e IPv6 no motor do servidor. É uma ferramenta de planejamento: nenhum pacote é enviado.

## Operações disponíveis

| Operação IP                | Entrada                                     | Resultado                                                    |
| -------------------------- | ------------------------------------------- | ------------------------------------------------------------ |
| Calculadora de sub-rede    | Rede com prefixo, como 192.0.2.0/26         | Rede, máscara, broadcast, primeiro e último host, quantidade |
| Classificar IPv4 / IPv6    | Um endereço                                 | Tipo: privado, documentação, loopback, multicast e outros    |
| CIDR: agregar e subdividir | Lista de redes e, opcionalmente, um prefixo | Super-rede ou sub-redes                                      |
| Planejamento VLSM          | Rede e demandas de hosts                    | Uma sub-rede por demanda, da maior para a menor              |

## Passo a passo

1. Escolha a operação em **Operação IP**.
2. Preencha os parâmetros. A máscara é informada como prefixo (/24).
3. No VLSM, informe as demandas separadas por vírgula, por exemplo `50, 20, 10, 2`. Marque **Permitir /31 e /32 para ponto a ponto IPv4** se quiser enlaces ponto a ponto mais econômicos.
4. Clique em **Calcular**. O resultado também fica salvo no [Histórico](#history).

## Como interpretar

No IPv4, o endereço de rede e o de broadcast não são atribuídos a hosts (exceto em /31 e /32). No IPv6 não existe broadcast e as sub-redes de LAN usam /64.

## Limitações

O cálculo verifica a aritmética, não o uso real dos endereços na rede.
