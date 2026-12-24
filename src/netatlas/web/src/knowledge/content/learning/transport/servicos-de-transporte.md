---
title: Serviços da camada de transporte — portas, sockets e multiplexação
summary: Comunicação fim a fim entre processos, o papel das portas, sockets, multiplexação e demultiplexação, e a diferença entre serviços com e sem conexão.
order: 1
level: Iniciante
keywords:
  [
    transporte,
    transport,
    fim a fim,
    end to end,
    porta,
    port,
    socket,
    multiplexação,
    demultiplexação,
    efêmera,
    ephemeral,
    well-known,
    orientado à conexão,
    sem conexão,
    quíntupla,
    5-tuple,
  ]
protocols: [tcp, udp, quic]
labs: [tcp-udp, real-tcp]
tools: [services]
refs: [kurose, rfc9293, rfc768, rfc6335, iana-ports, bonaventure]
---

## Definição

A **camada de transporte** oferece comunicação lógica entre **processos** que executam em hosts diferentes. A camada de rede leva datagramas de um host a outro; o transporte estende esse serviço até o processo certo dentro do host.

Ela só existe nos sistemas finais: roteadores, em geral, não olham cabeçalhos de transporte. Por isso se diz que o transporte é **fim a fim**.

## Analogia

Duas casas trocam cartas. O correio (camada de rede) entrega de casa a casa. Em cada casa, alguém recolhe as cartas e entrega a cada morador a que lhe pertence (transporte). O endereço da casa é o IP; o nome do morador é a porta.

## Portas

Uma **porta** é um número de 16 bits (0 a 65535) que identifica um ponto de comunicação dentro do host.

| Faixa       | Nome                               | Uso                                                       |
| ----------- | ---------------------------------- | --------------------------------------------------------- |
| 0–1023      | Portas de sistema (bem conhecidas) | Serviços padronizados: 22 SSH, 53 DNS, 80 HTTP, 443 HTTPS |
| 1024–49151  | Portas registradas                 | Serviços registrados na IANA                              |
| 49152–65535 | Portas dinâmicas                   | Portas efêmeras de clientes                               |

O número de porta é uma **convenção**, não uma garantia: um servidor web pode escutar na porta 8080, e um serviço qualquer pode usar a 443. Só observando o protocolo é possível saber o que está realmente ali.

## Sockets

O **socket** é a interface entre o processo e o transporte. Um servidor cria um socket, associa-o a uma porta (bind) e espera. O cliente cria um socket, recebe uma porta efêmera do sistema e envia ao endereço e porta do servidor.

## Multiplexação e demultiplexação

- **Multiplexação** (no emissor): reunir dados de vários sockets, acrescentar cabeçalhos com portas de origem e destino e entregar à camada de rede.
- **Demultiplexação** (no receptor): usar os campos do cabeçalho para entregar cada segmento ao socket certo.

A diferença entre UDP e TCP está em **quais campos** identificam o socket:

| Protocolo | Socket identificado por                     | Consequência                                                                |
| --------- | ------------------------------------------- | --------------------------------------------------------------------------- |
| UDP       | IP de destino e porta de destino            | Datagramas de clientes diferentes para a mesma porta chegam ao mesmo socket |
| TCP       | IP e porta de origem, IP e porta de destino | Cada conexão tem seu próprio socket no servidor                             |

Exemplo: um servidor web em 198.51.100.20:443 atende dois clientes ao mesmo tempo:

```text
192.0.2.10:51544 -> 198.51.100.20:443   (socket da conexão 1)
192.0.2.10:51545 -> 198.51.100.20:443   (socket da conexão 2)
203.0.113.7:40000 -> 198.51.100.20:443  (socket da conexão 3)
```

## Serviços que o transporte pode oferecer

| Serviço                      | TCP                    | UDP | QUIC                                 |
| ---------------------------- | ---------------------- | --- | ------------------------------------ |
| Entrega a processos (portas) | Sim                    | Sim | Sim (sobre portas UDP)               |
| Detecção de erros (checksum) | Sim                    | Sim | Sim (via UDP e cifragem autenticada) |
| Entrega confiável e ordenada | Sim                    | Não | Sim, por fluxo                       |
| Controle de fluxo            | Sim                    | Não | Sim                                  |
| Controle de congestionamento | Sim                    | Não | Sim                                  |
| Estabelecimento de conexão   | Sim (handshake)        | Não | Sim, com TLS 1.3 integrado           |
| Cifragem                     | Não (usa TLS por cima) | Não | Sim, obrigatória                     |
| Garantia de atraso ou vazão  | Não                    | Não | Não                                  |

## Orientado à conexão e sem conexão

- **Orientado à conexão (TCP):** antes de enviar dados, as partes trocam mensagens de controle e criam estado em ambos os lados. Ver [Conexão TCP](#learning/transport/conexao-tcp).
- **Sem conexão (UDP):** cada datagrama é independente; não há estado nem preparação.

## Relação com cibersegurança

- A varredura de portas descobre quais sockets estão escutando; isso revela serviços expostos, não vulnerabilidades.
- Firewalls filtram principalmente por portas e estados de conexão de transporte.
- Portas efêmeras previsíveis facilitam ataques de falsificação; sistemas modernos as escolhem aleatoriamente.

## Aplicação no NetAtlas

A verificação de porta TCP em **Serviços e protocolos** informa se a conexão foi aceita (há um socket escutando), recusada (o host respondeu, mas nada escuta) ou se o tempo esgotou (sem resposta — filtro, perda ou host inacessível).

::: experiment tcp

## Perguntas de revisão

Q: Por que o transporte é chamado de fim a fim?
A: Porque só é processado nos sistemas finais, não nos roteadores do caminho.

Q: Que campos o TCP usa para demultiplexar segmentos?
A: Endereço IP e porta de origem e endereço IP e porta de destino.

Q: Uma porta 443 aberta garante que o serviço é HTTPS?
A: Não. A porta é uma convenção; só a observação do protocolo confirma o serviço.
