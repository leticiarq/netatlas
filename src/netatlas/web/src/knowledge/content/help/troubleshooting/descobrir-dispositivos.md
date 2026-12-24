---
title: Descobrir os dispositivos conectados à rede
summary: O que o inventário passivo mostra, por que ele pode estar incompleto e como complementá-lo de forma autorizada.
order: 105
keywords:
  [
    dispositivos conectados,
    quem está na rede,
    listar hosts,
    inventário,
    mac,
    arp,
  ]
articles:
  [data-link/arp-e-ndp, application/dhcp, fundamentals/equipamentos-de-rede]
labs: [arp, real-discovery]
tools: [devices, alerts]
---

## Sintoma

Você quer saber quais equipamentos estão ligados na rede local.

## Como o NetAtlas faz isso

A página [Dispositivos](#devices) lê o cache de vizinhos do servidor: os pares IP/MAC que o sistema aprendeu com ARP (IPv4) e NDP (IPv6) ao trocar tráfego. Não há varredura ativa.

## Passo a passo

1. Clique em **Atualizar inventário passivo**.
2. Filtre por IP, MAC, interface ou fabricante.
3. Para incluir um equipamento autorizado que não aparece, faça um ping a ele em [Latência e perda](#latency) e atualize o inventário: a troca de ARP ou NDP o coloca no cache, mesmo que o ICMP seja filtrado.
4. Compare com a lista de concessões do servidor DHCP da rede, quando tiver acesso a ele.

## Como interpretar

Um cache vazio ou incompleto não prova ausência: entradas expiram em minutos e só existem para quem conversou com o servidor. Equipamentos em outras sub-redes não aparecem. MACs aleatórios fazem o mesmo aparelho surgir com endereços diferentes ao longo do tempo.
