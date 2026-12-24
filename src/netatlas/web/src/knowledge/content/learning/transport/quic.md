---
title: QUIC — transporte cifrado sobre UDP
summary: Por que o QUIC foi criado, como combina transporte e TLS 1.3 sobre UDP, fluxos independentes, migração de conexão e sua relação com o HTTP/3.
order: 7
level: Avançado
keywords:
  [
    quic,
    http/3,
    udp,
    tls 1.3,
    fluxo,
    stream,
    multiplexação,
    head-of-line blocking,
    bloqueio de cabeça de fila,
    0-rtt,
    connection id,
    migração,
  ]
protocols: [quic, udp, tls, http]
labs: [tcp-udp, tls]
tools: [services]
refs: [rfc9000, rfc9001, rfc9002, rfc9114, kurose]
---

## Definição

O **QUIC** é um protocolo de transporte padronizado pela IETF (RFC 9000) que oferece fluxos confiáveis, controle de congestionamento e **cifragem obrigatória**, rodando **sobre UDP**. É a base do **HTTP/3**.

Do ponto de vista das camadas, o QUIC cumpre funções de transporte, mas é implementado no espaço do usuário (dentro da aplicação ou de uma biblioteca), usando UDP para atravessar a rede.

## Problemas que o QUIC resolve

| Problema com TCP + TLS                                                                             | Solução no QUIC                                                                                 |
| -------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Handshake TCP e depois handshake TLS: duas ou mais idas e voltas antes dos dados                   | Um único handshake combinado; 1 RTT, ou 0-RTT para servidores já conhecidos                     |
| Bloqueio de cabeça de fila: perda de um segmento atrasa todos os fluxos HTTP/2                     | Fluxos independentes; uma perda só atrasa o fluxo afetado                                       |
| Conexão presa ao par de IPs e portas: muda de rede, cai a conexão                                  | Conexão identificada por um **Connection ID**; sobrevive à troca de Wi-Fi para rede móvel       |
| Evolução lenta: TCP fica no núcleo do sistema operacional e equipamentos intermediários interferem | Implementado em espaço de usuário; quase todo o cabeçalho é cifrado, dificultando interferência |

## Por que sobre UDP

Criar um novo protocolo de transporte diretamente sobre IP seria o caminho "puro", mas firewalls e NATs do mundo inteiro só deixam passar TCP e UDP. O UDP oferece o mínimo necessário (portas e checksum) e deixa o QUIC implementar o resto.

## Como funciona

1. O cliente envia um pacote Initial com o ClientHello do TLS 1.3.
2. O servidor responde com seu handshake TLS; chaves são derivadas.
3. A partir daí, tudo é cifrado — inclusive números de pacote e a maior parte do cabeçalho.
4. Dados de vários **fluxos** viajam em quadros (frames) dentro dos pacotes QUIC; cada fluxo tem numeração própria.

Diferenças importantes em relação ao TCP:

- Números de pacote **nunca se repetem**: uma retransmissão vai num pacote novo, o que elimina a ambiguidade na medição do RTT.
- Confirmações informam faixas de pacotes recebidos, como um SACK nativo.
- O controle de congestionamento segue princípios semelhantes aos do TCP (RFC 9002).

## 0-RTT e seus cuidados

Num reencontro com o mesmo servidor, o cliente pode enviar dados já no primeiro pacote. Esses dados podem ser **reenviados por um atacante** (replay), por isso só devem carregar requisições idempotentes, como um GET.

## Relação com cibersegurança

- A cifragem de quase todo o cabeçalho protege a privacidade, mas reduz a visibilidade de ferramentas de monitoramento e firewalls tradicionais.
- Algumas redes bloqueiam UDP 443; navegadores então voltam a HTTP/2 sobre TCP.
- Como roda sobre UDP, o QUIC limita o tamanho das respostas a clientes não validados para não servir de amplificador.

## Aplicação no NetAtlas

O teste HTTP do NetAtlas usa HTTP/1.1 sobre TCP e TLS, não QUIC. Mesmo assim, entender o QUIC explica por que um mesmo site pode se comportar de forma diferente em redes que bloqueiam UDP.

## Perguntas de revisão

Q: Sobre qual protocolo o QUIC roda?
A: Sobre UDP.

Q: Que problema do HTTP/2 sobre TCP o QUIC elimina?
A: O bloqueio de cabeça de fila no transporte: uma perda deixa de atrasar todos os fluxos.

Q: Por que dados 0-RTT devem ser idempotentes?
A: Porque podem ser repetidos por um atacante; uma operação repetida não deve causar efeitos indesejados.
