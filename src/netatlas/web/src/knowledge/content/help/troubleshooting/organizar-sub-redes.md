---
title: Organizar sub-redes
summary: Como planejar o endereçamento de uma rede dividindo um bloco em sub-redes do tamanho certo, com VLSM.
order: 107
keywords:
  [
    organizar rede,
    planejar endereços,
    sub-redes,
    vlsm,
    cidr,
    segmentar,
    vlan,
    endereçamento,
  ]
articles:
  [
    network/subnetting-cidr-vlsm,
    network/enderecamento-ipv4,
    data-link/vlans,
    security/firewalls-e-segmentacao,
  ]
labs: [subnetting, vlan, real-subnet]
tools: [ip-tools]
---

## Situação

Você precisa dividir um bloco de endereços entre setores, equipamentos e enlaces sem desperdício e sem sobreposição.

## Passo a passo no NetAtlas

1. Liste os grupos e quantos hosts cada um precisa, com folga para crescimento.
2. Em [Sub-redes](#ip-tools), escolha **Planejamento VLSM**, informe o bloco (por exemplo, 10.20.0.0/22) e as demandas separadas por vírgula.
3. Para enlaces entre roteadores, marque a opção de /31 ponto a ponto.
4. Use **Calculadora de sub-rede** em cada resultado para conferir gateway, broadcast e faixa de hosts.
5. Use **CIDR: agregar e subdividir** para verificar se as sub-redes resumem de volta ao bloco original nas rotas.

## Boas práticas

- Separe por função ou nível de confiança: usuários, servidores, impressoras, convidados, gerência.
- Combine cada sub-rede com uma VLAN e filtre o tráfego entre elas.
- Reserve uma convenção fixa para o gateway (por exemplo, o primeiro endereço utilizável).
- No IPv6, use /64 em cada LAN.
