---
title: Encontrar um dispositivo desconhecido
summary: Como investigar um dispositivo novo no inventário sem tratá-lo, de saída, como ameaça.
order: 111
keywords:
  [
    dispositivo desconhecido,
    intruso,
    novo dispositivo,
    mac estranho,
    quem é,
    invasor,
  ]
articles:
  [data-link/arp-e-ndp, security/ataques-conceituais, wireless/seguranca-wifi]
labs: [arp, real-discovery]
tools: [devices, alerts, services]
---

## Situação

Um IP ou MAC que você não reconhece apareceu em Dispositivos ou em Alertas.

## Hipóteses

- Um aparelho legítimo novo: celular, TV, impressora, visitante.
- Um aparelho conhecido usando MAC aleatório, que muda de endereço.
- Um equipamento não autorizado.

## Passo a passo no NetAtlas

1. Em [Dispositivos](#devices), veja a interface, a primeira observação e o fabricante estimado.
2. Se o MAC for localmente administrado, o fabricante não pode ser estimado; é muito comum em celulares.
3. Compare com as concessões do servidor DHCP e com quem tem acesso à rede.
4. Se for um equipamento autorizado a ser testado, verifique serviços esperados em [Serviços e protocolos](#services).
5. Em [Alertas](#alerts), veja se houve mudança de associação IP/MAC no mesmo período.

## Como interpretar

Um dispositivo novo não é uma ameaça confirmada. Mudanças repetidas no MAC associado ao IP do gateway merecem atenção, porque são compatíveis com falsificação de ARP — mas também com troca de equipamento. Na dúvida, identifique fisicamente o aparelho e, se ele não for autorizado, siga o procedimento da sua organização.
