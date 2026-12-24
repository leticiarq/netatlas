---
title: TCP — transporte confiável orientado a fluxo de bytes
summary: Visão geral do TCP — serviço oferecido, cabeçalho campo a campo, flags, números de sequência e de confirmação, MSS e opções.
order: 3
level: Intermediário
keywords:
  [
    tcp,
    transmission control protocol,
    segmento,
    segment,
    cabeçalho,
    header,
    flags,
    syn,
    ack,
    fin,
    rst,
    psh,
    urg,
    sequência,
    sequence,
    confirmação,
    acknowledgment,
    janela,
    window,
    mss,
    checksum,
    opções,
  ]
protocols: [tcp, ipv4, http, ssh, smtp]
labs: [tcp-handshake, tcp-udp, real-tcp]
tools: [services, packets]
refs: [rfc9293, kurose, rfc7323, rfc5681, rfc6298, bonaventure]
---

## Definição

O **TCP** (Transmission Control Protocol), especificado atualmente pela RFC 9293, oferece às aplicações um **fluxo de bytes confiável, ordenado e bidirecional** entre dois processos. Ele funciona sobre o IP, que pode perder, duplicar, atrasar ou reordenar pacotes, e esconde essas falhas da aplicação.

Características principais:

- **Orientado à conexão:** um handshake cria estado nos dois lados antes dos dados.
- **Ponto a ponto:** uma conexão liga exatamente dois sockets.
- **Full-duplex:** dados fluem nos dois sentidos ao mesmo tempo.
- **Fluxo de bytes:** não preserva limites de mensagens; a aplicação define onde cada mensagem termina.
- **Controle de fluxo e de congestionamento:** não sobrecarrega o receptor nem a rede.

## Cabeçalho

Selecione cada campo para ver sua função.

::: diagram header tcp

| Campo                        | Bits     | Função                                                      |
| ---------------------------- | -------- | ----------------------------------------------------------- |
| Porta de origem e de destino | 16 + 16  | Identificam os sockets                                      |
| Número de sequência          | 32       | Posição, no fluxo, do primeiro byte de dados deste segmento |
| Número de confirmação        | 32       | Próximo byte esperado do outro lado (válido com a flag ACK) |
| Comprimento do cabeçalho     | 4        | Em palavras de 32 bits; mínimo 5 (20 bytes)                 |
| Flags                        | 8        | CWR, ECE, URG, ACK, PSH, RST, SYN, FIN                      |
| Janela                       | 16       | Quantos bytes o receptor aceita receber além do confirmado  |
| Checksum                     | 16       | Cabeçalho, dados e pseudo-cabeçalho IP                      |
| Ponteiro urgente             | 16       | Raramente usado                                             |
| Opções                       | variável | MSS, escala de janela, SACK, carimbos de tempo              |

## Flags

| Flag      | Significado                                                                           |
| --------- | ------------------------------------------------------------------------------------- |
| SYN       | Sincronizar números de sequência: abre a conexão                                      |
| ACK       | O campo de confirmação é válido; presente em quase todos os segmentos após o primeiro |
| FIN       | O remetente terminou de enviar dados                                                  |
| RST       | Reinicia (aborta) a conexão; também é a resposta a um segmento para porta sem socket  |
| PSH       | Pede entrega imediata dos dados à aplicação                                           |
| URG       | O ponteiro urgente é válido                                                           |
| ECE e CWR | Notificação explícita de congestionamento (ECN)                                       |

## Sequência e confirmação

O TCP numera **bytes**, não segmentos. Cada lado escolhe um número de sequência inicial (ISN) aleatório no handshake.

Exemplo: o cliente com ISN 1000 envia 500 bytes; depois do SYN (que consome um número), o primeiro byte de dados tem sequência 1001. O servidor confirma com ACK 1501: "recebi tudo até o byte 1500; espero o 1501". Esse esquema é **cumulativo**: um único ACK confirma todos os bytes anteriores.

## MSS

O **MSS** (Maximum Segment Size) é o maior volume de dados que cabe num segmento, anunciado como opção no SYN. Em Ethernet com IPv4: 1500 − 20 − 20 = 1460 bytes. O TCP divide o fluxo da aplicação em segmentos de até esse tamanho.

## Como as peças se encaixam

| Problema do IP                | Mecanismo do TCP                                                 | Onde estudar                                                                         |
| ----------------------------- | ---------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| Perda                         | Confirmações e retransmissão por temporizador ou ACKs duplicados | [Entrega confiável](#learning/transport/entrega-confiavel)                           |
| Reordenação e duplicação      | Números de sequência                                             | [Entrega confiável](#learning/transport/entrega-confiavel)                           |
| Receptor lento                | Janela anunciada                                                 | [Fluxo e congestionamento](#learning/transport/controle-de-fluxo-e-congestionamento) |
| Rede congestionada            | Janela de congestionamento                                       | [Fluxo e congestionamento](#learning/transport/controle-de-fluxo-e-congestionamento) |
| Saber que o outro lado existe | Handshake de três vias                                           | [Conexão TCP](#learning/transport/conexao-tcp)                                       |

::: lab tcp-handshake

## Relação com cibersegurança

- **Inundação de SYN:** o atacante envia muitos SYN sem completar o handshake, esgotando recursos do servidor. Mitigação: SYN cookies.
- **Varredura de portas:** um SYN que recebe SYN-ACK revela porta aberta; RST revela porta fechada; silêncio sugere filtro.
- **Injeção e reset de conexões:** exigem acertar números de sequência; ISNs aleatórios dificultam o ataque.
- O TCP não cifra dados; confidencialidade vem do TLS.

## Aplicação no NetAtlas

A verificação TCP de **Serviços e protocolos** executa o handshake com uma porta autorizada e mede o tempo de conexão. Em **Análise de pacotes**, os filtros de protocolo TCP e de porta ajudam a examinar segmentos num arquivo PCAP autorizado.

## Perguntas de revisão

Q: O que o TCP numera: segmentos ou bytes?
A: Bytes. O número de sequência indica a posição do primeiro byte de dados do segmento no fluxo.

Q: Um ACK com valor 5001 confirma o quê?
A: Que todos os bytes até o 5000 foram recebidos e que o próximo esperado é o 5001.

Q: O TCP preserva os limites das mensagens da aplicação?
A: Não. Ele entrega um fluxo de bytes; a aplicação precisa delimitar suas mensagens.
