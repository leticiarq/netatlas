---
title: Ethernet — quadros e endereços MAC
summary: A tecnologia de enlace dominante em redes cabeadas — formato do quadro, endereços MAC, EtherType, tamanhos mínimo e máximo e a evolução do barramento ao switch full-duplex.
order: 1
level: Iniciante
keywords:
  [
    ethernet,
    ieee 802.3,
    quadro,
    frame,
    mac,
    endereço mac,
    mac address,
    oui,
    ethertype,
    fcs,
    crc,
    preâmbulo,
    sfd,
    broadcast,
    unicast,
    multicast,
    endereço aleatório,
    gigabit,
  ]
protocols: [ethernet, arp, ipv4, ipv6]
labs: [arp, encapsulation, real-discovery]
tools: [devices, packets]
refs: [ieee-8023, rfc894, rfc2464, rfc9542, kurose]
---

## Definição

**Ethernet** é a família de padrões IEEE 802.3 para redes locais cabeadas. Ela define a camada física (cabos, velocidades, sinais) e a camada de enlace (formato do quadro e endereçamento). Surgiu nos anos 1970 com um cabo coaxial compartilhado e hoje opera de 10 Mbit/s a centenas de Gbit/s, quase sempre com switches e enlaces full-duplex.

## O quadro Ethernet II

::: diagram header ethernet

| Campo                 | Bytes     | Função                                                       |
| --------------------- | --------- | ------------------------------------------------------------ |
| Preâmbulo             | 7         | Sincronização do relógio do receptor (camada física)         |
| SFD                   | 1         | Marca o início do quadro                                     |
| MAC de destino        | 6         | Para quem é o quadro                                         |
| MAC de origem         | 6         | Quem enviou                                                  |
| Tag 802.1Q (opcional) | 4         | Identificador de VLAN e prioridade                           |
| EtherType             | 2         | Protocolo da carga: 0x0800 IPv4, 0x86DD IPv6, 0x0806 ARP     |
| Payload               | 46 a 1500 | Dados da camada de cima; completados até 46 se forem menores |
| FCS                   | 4         | CRC-32 para detectar erros                                   |

Tamanho do quadro sem preâmbulo e SFD: de 64 a 1518 bytes (1522 com tag de VLAN). O mínimo de 64 bytes tem origem histórica: garantia que uma colisão fosse percebida enquanto o quadro ainda estava sendo transmitido no meio compartilhado.

## Endereços MAC

Um endereço MAC tem **48 bits**, escritos em hexadecimal: `00:00:5e:00:53:2a` ou `00-00-5E-00-53-2A`.

| Parte                     | Bits         | Significado                                |
| ------------------------- | ------------ | ------------------------------------------ |
| OUI                       | 24 primeiros | Identifica o fabricante (registro do IEEE) |
| Específico do dispositivo | 24 últimos   | Atribuído pelo fabricante                  |

Dois bits do primeiro octeto têm significado especial:

- **I/G (bit menos significativo):** 0 = individual (unicast); 1 = grupo (multicast ou broadcast).
- **U/L (segundo bit menos significativo):** 0 = administrado globalmente (gravado de fábrica); 1 = administrado localmente.

O endereço `ff:ff:ff:ff:ff:ff` é o **broadcast**.

### MAC aleatório

Celulares e notebooks modernos usam **endereços aleatórios** por rede Wi-Fi para dificultar o rastreamento. Eles têm o bit U/L ligado e um OUI que não corresponde a fabricante algum. Por isso a identificação do fabricante pelo MAC é sempre uma estimativa.

## MAC e IP: papéis diferentes

|                  | Endereço MAC                | Endereço IP               |
| ---------------- | --------------------------- | ------------------------- |
| Camada           | Enlace                      | Rede                      |
| Alcance          | O enlace local              | Fim a fim, entre redes    |
| Muda no caminho? | Sim, a cada salto           | Não (salvo NAT)           |
| Estrutura        | Plana (fabricante + número) | Hierárquica (rede + host) |

A ligação entre os dois, no IPv4, é feita pelo [ARP](#learning/data-link/arp-e-ndp).

## Do barramento ao switch

| Época                      | Topologia                         | Acesso ao meio                               | Duplex |
| -------------------------- | --------------------------------- | -------------------------------------------- | ------ |
| Coaxial (10BASE5, 10BASE2) | Barramento                        | CSMA/CD                                      | Half   |
| Hubs com par trançado      | Estrela física, barramento lógico | CSMA/CD                                      | Half   |
| Switches                   | Estrela                           | Sem disputa: cada porta é um enlace dedicado | Full   |

Com switches e full-duplex, não há colisões, e o CSMA/CD deixou de ser necessário na prática. Ver [Acesso ao meio](#learning/data-link/acesso-ao-meio).

## Velocidades comuns

| Padrão        | Velocidade | Meio típico                           |
| ------------- | ---------- | ------------------------------------- |
| 100BASE-TX    | 100 Mbit/s | Par trançado categoria 5              |
| 1000BASE-T    | 1 Gbit/s   | Par trançado categoria 5e ou superior |
| 10GBASE-T     | 10 Gbit/s  | Par trançado categoria 6A             |
| 10GBASE-SR/LR | 10 Gbit/s  | Fibra multimodo / monomodo            |

## Relação com cibersegurança

- Endereços MAC podem ser alterados por software; não servem como autenticação forte.
- Inundar um switch com MACs falsos pode esgotar sua tabela e fazê-lo enviar quadros a todas as portas, facilitando a escuta. Mitigação: limitar MACs por porta.
- O controle de acesso à rede baseado em 802.1X autentica o dispositivo antes de liberar a porta.

## Aplicação no NetAtlas

**Dispositivos** mostra MACs observados passivamente e o fabricante estimado pelo OUI. **Análise de pacotes** exibe os campos Ethernet de cada quadro num PCAP autorizado.

## Perguntas de revisão

Q: Qual o EtherType de um quadro que carrega IPv6?
A: 0x86DD.

Q: Por que o fabricante deduzido pelo MAC é apenas uma estimativa?
A: Porque MACs podem ser alterados e muitos dispositivos usam endereços aleatórios administrados localmente.

Q: O MAC de origem de um pacote vindo da Internet é o do servidor remoto?
A: Não. É o MAC do último roteador do caminho, pois o cabeçalho de enlace é reescrito a cada salto.
