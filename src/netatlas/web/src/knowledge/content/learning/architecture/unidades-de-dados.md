---
title: Unidades de dados — mensagem, segmento, datagrama, pacote e quadro
summary: Os nomes das PDUs em cada camada, por que "datagrama" tem dois sentidos e como cabeçalho, payload e trailer se relacionam.
order: 4
level: Iniciante
keywords:
  [
    pdu,
    unidade de dados,
    mensagem,
    segmento,
    segment,
    datagrama,
    datagram,
    pacote,
    packet,
    quadro,
    frame,
    bit,
    payload,
    cabeçalho,
    mtu,
  ]
protocols: [tcp, udp, ipv4, ethernet]
labs: [encapsulation]
tools: [packets]
refs: [kurose, bonaventure, rfc9293, rfc768, rfc791]
---

## Definição

Uma **PDU** (Protocol Data Unit, unidade de dados de protocolo) é o bloco de dados que uma camada troca com sua camada par do outro lado. Toda PDU tem duas partes: o **cabeçalho**, com informações de controle daquela camada, e a **carga útil** (payload), que é a PDU da camada de cima. Algumas camadas acrescentam também um **trailer**.

## Nomes por camada

| Camada     | PDU                                       | Exemplo de cabeçalho                  |
| ---------- | ----------------------------------------- | ------------------------------------- |
| Aplicação  | mensagem                                  | linha de requisição e cabeçalhos HTTP |
| Transporte | segmento (TCP) ou datagrama (UDP)         | portas, sequência, confirmação        |
| Rede       | datagrama IP, comumente chamado de pacote | endereços IP, TTL, protocolo          |
| Enlace     | quadro (frame)                            | endereços MAC, tipo, FCS              |
| Física     | bits                                      | —                                     |

## Dois sentidos de "datagrama"

"Datagrama" significa uma unidade enviada de forma independente, sem conexão. Por isso o termo aparece em duas camadas:

- **Datagrama UDP:** a PDU de transporte do UDP.
- **Datagrama IP:** a PDU de rede do IP.

Kurose e Ross usam "segmento" para a PDU de transporte em geral e "datagrama" para a de rede. No dia a dia, "pacote" é usado de forma genérica para qualquer PDU — o contexto deixa claro.

## Payload e cabeçalho em cada nível

Um quadro Ethernet que carrega uma página web:

```text
| Ethernet | IPv4 | TCP | HTTP (mensagem) | FCS |
           |<------------- payload do quadro --->|
                  |<------ payload do IP ------->|
                        |<-- payload TCP --->|
```

O payload de uma camada inclui todos os cabeçalhos das camadas de cima. Por isso o "tamanho do pacote" depende de qual camada se está medindo.

## Limites de tamanho

Cada enlace impõe um tamanho máximo para o payload do quadro, a **MTU** (Maximum Transmission Unit). Em Ethernet, a MTU padrão é 1500 bytes. Disso decorrem outros limites:

| Medida                            | Valor típico em Ethernet com IPv4 e TCP |
| --------------------------------- | --------------------------------------- |
| MTU (payload do quadro)           | 1500 bytes                              |
| Maior datagrama IP sem fragmentar | 1500 bytes                              |
| MSS (maior payload TCP)           | 1500 − 20 − 20 = 1460 bytes             |
| Quadro completo, sem preâmbulo    | 1500 + 14 + 4 = 1518 bytes              |

O que acontece quando um datagrama excede a MTU é tema de [MTU e fragmentação](#learning/network/mtu-e-fragmentacao).

## Mensagens grandes

Uma mensagem de aplicação pode ter megabytes. O TCP trata os dados como um fluxo de bytes e os divide em segmentos que cabem no MSS; o receptor reordena e entrega o fluxo na ordem certa. O UDP, por outro lado, preserva os limites de cada mensagem: um datagrama UDP grande demais é fragmentado pelo IP, o que é frágil, por isso aplicações sobre UDP costumam limitar o tamanho das mensagens.

## Relação com cibersegurança

Ataques exploram desencontros de tamanho: fragmentos sobrepostos para confundir filtros, cabeçalhos com comprimento inválido para derrubar implementações frágeis. Validar o tamanho declarado em cada cabeçalho é uma defesa básica de qualquer analisador.

## Aplicação no NetAtlas

Ao analisar uma captura, observe que o tamanho exibido por pacote corresponde ao quadro capturado. O [experimento de captura](#labs/real/pcap) mostra como interpretar o resumo.

## Perguntas de revisão

Q: Qual é a PDU da camada de rede?
A: O datagrama IP, comumente chamado de pacote.

Q: Qual o MSS típico de uma conexão TCP sobre IPv4 em Ethernet?
A: 1460 bytes: MTU de 1500 menos 20 do IPv4 e 20 do TCP.

Q: O payload de um quadro Ethernet inclui o cabeçalho TCP?
A: Sim. O payload do quadro é o datagrama IP inteiro, que contém o segmento TCP com seu cabeçalho.
