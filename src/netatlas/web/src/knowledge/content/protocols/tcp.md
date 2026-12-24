---
acronym: TCP
name: Transmission Control Protocol
category: transport
kind: Protocolo da camada de transporte orientado à conexão
layer: Transporte (4)
purpose: Oferecer às aplicações um fluxo de bytes confiável, ordenado e full-duplex, com controle de fluxo e de congestionamento.
transport: É o próprio protocolo de transporte; é carregado diretamente pelo IP (número de protocolo 6)
ports: Define portas de 16 bits (0 a 65535) que identificam os sockets; serviços usam portas convencionais, como 443 para HTTPS
header: tcp
sequence: tcp
related: [ipv4, ipv6, udp, quic, tls, http]
refs: [rfc9293, rfc5681, rfc6298, rfc7323, rfc4987]
labs: [tcp-handshake, tcp-udp, real-tcp]
tools: [services, diagnostics, packets]
articles:
  [
    transport/tcp,
    transport/conexao-tcp,
    transport/entrega-confiavel,
    transport/controle-de-fluxo-e-congestionamento,
    transport/tcp-vs-udp,
  ]
keywords:
  [
    tcp,
    transmission control protocol,
    handshake,
    syn,
    ack,
    fin,
    rst,
    sequência,
    janela,
    congestionamento,
    retransmissão,
    segmento,
  ]
---

## Funcionamento

O TCP estabelece uma conexão com o three-way handshake (SYN, SYN-ACK, ACK), numera cada byte enviado, confirma o recebimento com ACKs cumulativos, retransmite o que se perde (por temporizador ou por ACKs duplicados), respeita a janela anunciada pelo receptor e ajusta a taxa de envio pelo controle de congestionamento. A conexão é encerrada com FIN em cada sentido ou abortada com RST.

## Tipos de segmentos (por flags)

| Flags     | Uso                                                   |
| --------- | ----------------------------------------------------- |
| SYN       | Abrir conexão e sincronizar números de sequência      |
| SYN + ACK | Aceitar a abertura                                    |
| ACK       | Confirmar dados; presente em quase todos os segmentos |
| PSH + ACK | Dados para entrega imediata à aplicação               |
| FIN + ACK | Encerrar um sentido da conexão                        |
| RST       | Recusar ou abortar (por exemplo, porta sem serviço)   |

## Exemplo de comunicação

```text
cliente:51544 -> servidor:443  SYN      seq=1000
servidor:443 -> cliente:51544  SYN,ACK  seq=5000 ack=1001
cliente:51544 -> servidor:443  ACK      seq=1001 ack=5001
cliente:51544 -> servidor:443  PSH,ACK  seq=1001 ack=5001 (517 bytes)
servidor:443 -> cliente:51544  ACK      seq=5001 ack=1518
```

## Características de segurança

O TCP não cifra nem autentica dados; para isso usa-se TLS. Os números de sequência iniciais aleatórios dificultam a injeção de segmentos. Ataques conhecidos incluem inundação de SYN (mitigada por SYN cookies) e resets forjados. Uma conexão aceita indica que há um serviço escutando, não que ele seja vulnerável; uma conexão recusada (RST) indica host alcançável sem serviço na porta.
