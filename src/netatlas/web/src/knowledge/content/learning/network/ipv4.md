---
title: IPv4 — o datagrama e seu cabeçalho
summary: O formato do datagrama IPv4 campo a campo, o papel de TTL, Protocolo e checksum, opções, DSCP/ECN e o que muda a cada salto.
order: 2
level: Intermediário
keywords:
  [
    ipv4,
    internet protocol,
    datagrama,
    cabeçalho,
    header,
    versão,
    ihl,
    dscp,
    ecn,
    comprimento total,
    identificação,
    flags,
    offset,
    ttl,
    protocolo,
    checksum,
    endereço de origem,
    endereço de destino,
  ]
protocols: [ipv4, icmp, tcp, udp]
labs: [encapsulation, ttl]
tools: [packets, routes]
refs: [rfc791, rfc2474, rfc3168, rfc1071, kurose, iana-protocols]
---

## Definição

O **IPv4** (RFC 791) é a versão do Internet Protocol que sustentou a expansão da Internet. Ele define o formato do **datagrama** e o endereçamento com **32 bits**. Cada datagrama é tratado de forma independente pelos roteadores.

## O cabeçalho

O cabeçalho tem 20 bytes sem opções. Selecione os campos para ver detalhes.

::: diagram header ipv4

| Campo                     | Bits     | Função                                                                 |
| ------------------------- | -------- | ---------------------------------------------------------------------- |
| Versão                    | 4        | Sempre 4                                                               |
| IHL                       | 4        | Tamanho do cabeçalho em palavras de 32 bits; 5 sem opções              |
| DSCP                      | 6        | Classe de serviço para priorização (QoS)                               |
| ECN                       | 2        | Sinalização de congestionamento sem descarte                           |
| Comprimento total         | 16       | Cabeçalho mais dados, em bytes; máximo 65 535                          |
| Identificação             | 16       | Agrupa os fragmentos de um mesmo datagrama                             |
| Flags                     | 3        | Reservado, DF (não fragmentar), MF (mais fragmentos)                   |
| Deslocamento do fragmento | 13       | Posição do fragmento, em unidades de 8 bytes                           |
| TTL                       | 8        | Limite de saltos; cada roteador decrementa e descarta ao chegar a zero |
| Protocolo                 | 8        | Protocolo da carga útil: 1 ICMP, 6 TCP, 17 UDP                         |
| Checksum do cabeçalho     | 16       | Protege só o cabeçalho; recalculado a cada salto                       |
| Endereço de origem        | 32       | Quem enviou                                                            |
| Endereço de destino       | 32       | Para quem é o datagrama                                                |
| Opções                    | variável | Raramente usadas; muitas redes as descartam                            |

## O que muda a cada salto

Um roteador que encaminha um datagrama IPv4:

1. Verifica o checksum do cabeçalho; se falhar, descarta.
2. Decrementa o TTL; se chegar a 0, descarta e envia ao remetente um ICMP "Time Exceeded".
3. Recalcula o checksum, já que o TTL mudou.
4. Fragmenta, se necessário e permitido.
5. Encapsula num novo quadro de enlace.

Endereços de origem e destino **não mudam** no caminho — exceto quando há NAT, que os reescreve deliberadamente.

## TTL

O nome vem de "time to live", mas na prática é um contador de saltos. Ele impede que um datagrama preso num laço de roteamento circule para sempre. O valor inicial é escolhido pelo sistema operacional (64 e 128 são comuns). O traceroute explora o TTL para descobrir o caminho; ver [TTL e traceroute](#learning/network/ttl-e-traceroute).

## Protocolo

O campo Protocolo diz a quem entregar a carga útil no destino. É o elo entre as camadas de rede e de transporte. Os valores vêm do registro de números de protocolo da IANA.

## DSCP e ECN

O antigo campo "Type of Service" foi redefinido: 6 bits para **DSCP** (classes de tratamento, como prioridade para voz) e 2 bits para **ECN** (marcar congestionamento sem descartar). Redes podem ignorar ou reescrever o DSCP em suas fronteiras.

## Exemplo

Um datagrama com TCP e 1460 bytes de dados:

```text
Versão=4  IHL=5  DSCP=0  ECN=0  Comprimento total=1500
Identificação=0x1c46  Flags=DF  Deslocamento=0
TTL=64  Protocolo=6 (TCP)  Checksum=0x(calculado)
Origem=192.0.2.10  Destino=198.51.100.20
```

## Relação com cibersegurança

- O endereço de origem não é autenticado; pode ser forjado.
- O TTL observado pode dar pistas sobre o sistema operacional e a distância do emissor.
- Opções IP como "source routing" permitiam ao emissor escolher o caminho e são bloqueadas por questões de segurança.
- Fragmentos sobrepostos já foram usados para escapar de filtros; equipamentos modernos remontam antes de inspecionar.

## Aplicação no NetAtlas

Em **Análise de pacotes**, o filtro de protocolo IPv4 mostra endereços, TTL e protocolo de cada datagrama num arquivo PCAP autorizado. **Rotas** mostra os efeitos do TTL salto a salto.

## Perguntas de revisão

Q: Quantos bytes tem o cabeçalho IPv4 sem opções?
A: 20 bytes.

Q: Por que o checksum do cabeçalho IPv4 é recalculado a cada salto?
A: Porque o TTL muda em cada roteador, alterando o conteúdo do cabeçalho.

Q: O que o roteador faz quando o TTL chega a zero?
A: Descarta o datagrama e envia ao remetente uma mensagem ICMP Time Exceeded.
