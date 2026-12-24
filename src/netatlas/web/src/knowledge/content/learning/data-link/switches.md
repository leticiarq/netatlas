---
title: Switches, tabelas MAC e domínios de colisão e de broadcast
summary: Como um switch aprende endereços, decide entre encaminhar, filtrar ou inundar, e como switches e roteadores delimitam domínios de colisão e de broadcast.
order: 2
level: Iniciante
keywords:
  [
    switch,
    comutador,
    tabela mac,
    mac table,
    cam,
    aprendizado,
    learning,
    inundação,
    flooding,
    encaminhamento,
    filtragem,
    domínio de colisão,
    collision domain,
    domínio de broadcast,
    broadcast domain,
    envelhecimento,
    aging,
  ]
protocols: [ethernet, arp]
labs: [arp, vlan]
tools: [devices]
refs: [ieee-8023, ieee-8021q, kurose, netacad-essentials]
---

## Definição

Um **switch** Ethernet é um equipamento de camada de enlace que recebe quadros por uma porta e os envia apenas pela porta onde está o destino. Ele é **transparente**: os hosts não sabem que ele existe e não precisam configurá-lo.

## Aprendizado automático

O switch mantém uma **tabela MAC** (às vezes chamada de tabela CAM): para cada endereço MAC, a porta onde ele foi visto e um tempo de envelhecimento.

Ao receber um quadro:

1. **Aprender:** registra o MAC de **origem** associado à porta de entrada.
2. **Decidir pelo MAC de destino:**
   - destino conhecido e em outra porta → **encaminha** só para ela;
   - destino conhecido e na mesma porta de entrada → **filtra** (descarta);
   - destino desconhecido, broadcast ou multicast sem controle → **inunda** todas as portas, exceto a de entrada.

Entradas não renovadas expiram (tipicamente após cinco minutos), para acompanhar dispositivos que mudam de porta.

## Exemplo passo a passo

Switch com portas 1 a 4; hosts A (porta 1), B (2), C (3). Tabela vazia.

| Evento                  | Tabela depois | Ação                                   |
| ----------------------- | ------------- | -------------------------------------- |
| A envia para B          | A→1           | B desconhecido: inunda portas 2, 3 e 4 |
| B responde para A       | A→1, B→2      | A conhecido: envia só pela porta 1     |
| C envia broadcast (ARP) | A→1, B→2, C→3 | Broadcast: inunda portas 1, 2 e 4      |
| A envia para C          | sem mudança   | C conhecido: envia só pela porta 3     |

::: lab arp

## Domínios de colisão e de broadcast

- **Domínio de colisão:** conjunto de interfaces cujas transmissões simultâneas colidem. Num hub, todas as portas formam um único domínio. Num switch, **cada porta é um domínio separado**; em full-duplex, não há colisões.
- **Domínio de broadcast:** conjunto de interfaces que recebem o broadcast umas das outras. **Switches não separam** domínios de broadcast (inundam o broadcast); **roteadores separam**, e as **VLANs** dividem um switch em vários domínios.

| Equipamento      | Separa domínios de colisão? | Separa domínios de broadcast? |
| ---------------- | --------------------------- | ----------------------------- |
| Hub              | Não                         | Não                           |
| Switch           | Sim (cada porta)            | Não (sem VLANs)               |
| Switch com VLANs | Sim                         | Sim, uma por VLAN             |
| Roteador         | Sim                         | Sim (cada interface)          |

Exemplo: 3 switches interligados e 1 roteador com duas interfaces, uma para cada grupo de switches → 2 domínios de broadcast e tantos domínios de colisão quanto portas ativas.

## Switch versus roteador

|            | Switch                    | Roteador                                  |
| ---------- | ------------------------- | ----------------------------------------- |
| Camada     | Enlace                    | Rede                                      |
| Decide por | Endereço MAC              | Endereço IP                               |
| Tabela     | Aprendida automaticamente | Configurada ou calculada por protocolos   |
| Broadcast  | Inunda                    | Não encaminha                             |
| Laços      | Exige Spanning Tree       | TTL limita danos; protocolos evitam laços |

Switches de **camada 3** combinam as duas funções, roteando entre VLANs em hardware.

## Relação com cibersegurança

- **Inundação da tabela MAC:** muitos MACs falsos enchem a tabela; o switch passa a inundar quadros unicast, expondo tráfego. Defesa: limitar MACs por porta (port security).
- **Escuta:** num switch, um host comum não vê o tráfego entre outros hosts. Para monitorar, usa-se uma porta espelho (SPAN), configurada de forma autorizada.
- Portas não usadas devem ficar desativadas ou numa VLAN isolada.

## Aplicação no NetAtlas

**Dispositivos** usa a tabela de vizinhos do servidor (ARP/NDP), não a tabela MAC do switch. As duas têm papéis diferentes: a do switch liga MAC a porta; a de vizinhos liga IP a MAC.

## Perguntas de revisão

Q: Que endereço o switch usa para aprender: origem ou destino?
A: O MAC de origem dos quadros recebidos.

Q: O que o switch faz com um quadro para um MAC que não está na tabela?
A: Inunda por todas as portas, exceto a de entrada.

Q: Quantos domínios de broadcast há numa rede com dois switches ligados entre si, sem VLANs e sem roteador?
A: Um só; switches não separam domínios de broadcast.
