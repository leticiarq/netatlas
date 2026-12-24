---
title: MTU e fragmentação
summary: O limite de tamanho de cada enlace, como o IPv4 fragmenta e remonta datagramas, por que a fragmentação é evitada, Path MTU Discovery e o comportamento do IPv6.
order: 6
level: Avançado
keywords:
  [
    mtu,
    maximum transmission unit,
    fragmentação,
    fragmentation,
    remontagem,
    reassembly,
    df,
    mf,
    offset,
    identificação,
    pmtud,
    path mtu discovery,
    mss,
    packet too big,
    fragmentation needed,
    jumbo frame,
  ]
protocols: [ipv4, ipv6, icmp, icmpv6, tcp]
labs: [encapsulation]
tools: [diagnostics]
refs: [rfc791, rfc1191, rfc8201, rfc8200, kurose]
---

## Definição

A **MTU** (Maximum Transmission Unit) é o maior payload que um enlace aceita num quadro. Em Ethernet, 1500 bytes; em túneis e VPNs, menos, porque parte do espaço vai para cabeçalhos extras. A **Path MTU** é a menor MTU de todos os enlaces do caminho.

## O problema

Um datagrama de 1500 bytes sai de uma rede Ethernet e precisa atravessar um túnel com MTU de 1400. Ele não cabe. Há duas saídas: **fragmentar** o datagrama ou **descartá-lo e avisar** a origem para enviar menos.

## Fragmentação no IPv4

Um roteador IPv4 pode dividir o datagrama em fragmentos menores. Três campos do cabeçalho controlam isso:

| Campo                    | Função                                                 |
| ------------------------ | ------------------------------------------------------ |
| Identificação            | Mesmo valor em todos os fragmentos de um datagrama     |
| Flag MF (more fragments) | 1 em todos os fragmentos, exceto o último              |
| Deslocamento             | Posição dos dados do fragmento, em unidades de 8 bytes |

A **remontagem só acontece no destino final**, nunca nos roteadores intermediários.

### Exemplo resolvido

Datagrama de 3000 bytes (20 de cabeçalho + 2980 de dados), MTU de saída 1400. Cada fragmento tem 20 bytes de cabeçalho, então sobram 1380 para dados. Como o deslocamento é contado em unidades de 8 bytes, os fragmentos que não são o último levam 1376 bytes (172 × 8), o maior múltiplo de 8 que cabe.

| Fragmento | Bytes de dados   | Deslocamento (×8) | MF  | Tamanho total |
| --------- | ---------------- | ----------------- | --- | ------------- |
| 1         | 0–1375 (1376)    | 0                 | 1   | 1396          |
| 2         | 1376–2751 (1376) | 172               | 1   | 1396          |
| 3         | 2752–2979 (228)  | 344               | 0   | 248           |

## Por que evitar a fragmentação

- Perder **um** fragmento obriga a retransmitir o datagrama **inteiro**.
- Remontagem consome memória e processamento no destino.
- Firewalls e NAT têm dificuldade com fragmentos que não trazem as portas (só o primeiro tem o cabeçalho de transporte).
- Fragmentos já foram usados para evadir inspeção e esgotar recursos.

## Path MTU Discovery

A alternativa é a origem descobrir a Path MTU e não exceder:

1. A origem envia datagramas com a flag **DF** (não fragmentar).
2. Um roteador que não consegue encaminhar descarta e responde com **ICMP "Fragmentation Needed"** (IPv4) ou **ICMPv6 "Packet Too Big"**, informando a MTU do próximo enlace.
3. A origem reduz o tamanho e tenta de novo.

O TCP aproveita isso ajustando o **MSS**. Se um firewall bloquear essas mensagens ICMP, surge um **buraco negro de PMTU**: conexões abrem (pacotes pequenos passam), mas travam ao enviar dados grandes. Por isso bloquear todo ICMP é um erro de configuração.

## IPv6

No IPv6, **roteadores nunca fragmentam**. Toda rede IPv6 deve ter MTU de pelo menos 1280 bytes. Se a origem precisar enviar algo maior que a Path MTU, ela mesma fragmenta, usando o cabeçalho de extensão de fragmento.

## Jumbo frames

Algumas redes de data center usam MTU de 9000 bytes para reduzir overhead. Todos os equipamentos do segmento precisam concordar; uma MTU inconsistente causa perdas difíceis de diagnosticar.

## Relação com cibersegurança

Bloquear ICMP indiscriminadamente quebra o PMTUD. Filtros devem permitir pelo menos as mensagens de "Fragmentation Needed" e "Packet Too Big". Fragmentos anômalos (sobrepostos, minúsculos) são sinal de tentativa de evasão.

## Aplicação no NetAtlas

Um site que abre a conexão TCP, mas trava ao carregar, pode estar sofrendo com MTU. O teste TCP de **Conectividade** e **Serviços e protocolos** mostra que a conexão abre; o teste HTTP mostra se a resposta chega.

## Perguntas de revisão

Q: Onde um datagrama IPv4 fragmentado é remontado?
A: Somente no destino final.

Q: Por que um firewall que bloqueia todo ICMP pode travar conexões?
A: Porque impede que as mensagens de Fragmentation Needed ou Packet Too Big cheguem à origem, quebrando a descoberta de Path MTU.

Q: Qual a MTU mínima exigida pelo IPv6?
A: 1280 bytes.
