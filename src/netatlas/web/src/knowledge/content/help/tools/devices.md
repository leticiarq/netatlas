---
title: Dispositivos
summary: Inventário passivo das associações IP/MAC que o servidor já conhece pelo cache de vizinhos ARP e NDP.
order: 11
tool: devices
keywords:
  [dispositivos, inventário, arp, ndp, vizinhos, mac, fabricante, oui, hosts]
articles:
  [data-link/arp-e-ndp, data-link/ethernet, fundamentals/equipamentos-de-rede]
labs: [arp, real-discovery]
tools: [alerts, dashboard]
---

## Para que serve

Lista os dispositivos com que o servidor trocou tráfego recentemente na rede local, a partir do cache de vizinhos do sistema operacional (ARP no IPv4, NDP no IPv6). Também registra associações vistas nos ciclos de monitoramento.

## Passo a passo

1. Clique em **Atualizar inventário passivo**. O servidor lê o próprio cache; nenhuma varredura é iniciada.
2. Confira a mensagem com a quantidade de observações e de dispositivos novos nesta coleta.
3. Use **Filtrar nesta página por IP, MAC, interface ou fabricante** para localizar um equipamento.
4. Observe a coluna **Primeira observação** para saber desde quando ele aparece.

## Como interpretar

- O fabricante é estimado pelo prefixo OUI do MAC e pode estar errado.
- Celulares e notebooks modernos costumam usar MAC aleatório (localmente administrado); o fabricante não aparece nesse caso.
- Um dispositivo ausente da lista pode estar ligado: o cache só contém quem conversou recentemente com o servidor.
- Um dispositivo novo não é uma ameaça confirmada. Veja o guia [Encontrar um dispositivo desconhecido](#help/troubleshooting/dispositivo-desconhecido).

## Limitações

Não há varredura ativa, por decisão de segurança. Dispositivos em outras sub-redes não aparecem, porque o cache de vizinhos cobre apenas os enlaces diretamente conectados.
