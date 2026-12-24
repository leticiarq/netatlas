---
title: UDP — transporte sem conexão
summary: O protocolo de transporte mais simples da Internet — cabeçalho de 8 bytes, checksum, ausência de garantias — e por que DNS, DHCP, NTP, jogos, voz e o QUIC o preferem.
order: 2
level: Iniciante
keywords:
  [
    udp,
    user datagram protocol,
    datagrama,
    sem conexão,
    connectionless,
    checksum,
    porta,
    cabeçalho,
    header,
    tempo real,
    streaming,
  ]
protocols: [udp, dns, dhcp, ntp, snmp, quic]
labs: [tcp-udp, dns]
tools: [services, packets]
refs: [rfc768, kurose, rfc1071, bonaventure]
---

## Definição

O **UDP** (User Datagram Protocol), definido na RFC 768, acrescenta ao IP apenas duas coisas: **portas** (multiplexação) e um **checksum** para detecção de erros. Não há conexão, confirmação, retransmissão, ordenação, controle de fluxo nem controle de congestionamento.

## Por que usar algo tão simples

| Vantagem                | Explicação                                                                                                         |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------ |
| Sem atraso de conexão   | O primeiro datagrama já leva dados — útil para consultas curtas como DNS                                           |
| Sem estado              | Servidores atendem muitos clientes sem guardar informações por conexão                                             |
| Cabeçalho pequeno       | 8 bytes, contra 20 ou mais do TCP                                                                                  |
| Controle pela aplicação | A aplicação decide quando enviar e o que fazer com perdas, sem ser freada pelo controle de congestionamento do TCP |

Aplicações em tempo real preferem um dado novo a um dado antigo retransmitido: num jogo ou numa chamada de voz, um pacote que chega atrasado é inútil.

## Cabeçalho

::: diagram header udp

| Campo            | Tamanho | Função                                                              |
| ---------------- | ------- | ------------------------------------------------------------------- |
| Porta de origem  | 16 bits | Porta do remetente (opcional em IPv4; zero se não usada)            |
| Porta de destino | 16 bits | Identifica o socket de destino                                      |
| Comprimento      | 16 bits | Tamanho do cabeçalho mais os dados, em bytes; mínimo 8              |
| Checksum         | 16 bits | Verifica cabeçalho, dados e um pseudo-cabeçalho com os endereços IP |

O checksum é a soma em complemento de um de palavras de 16 bits (RFC 1071). Em IPv4 é opcional; em IPv6 é obrigatório, porque o cabeçalho IPv6 não tem checksum próprio.

## Quem usa UDP

| Protocolo         | Porta convencional | Por que UDP                                                          |
| ----------------- | ------------------ | -------------------------------------------------------------------- |
| DNS               | 53                 | Consultas curtas, uma pergunta e uma resposta                        |
| DHCP              | 67 e 68            | O cliente ainda não tem IP; usa broadcast                            |
| NTP               | 123                | Mensagens pequenas; precisão de tempo prejudicada por retransmissões |
| SNMP              | 161 e 162          | Consultas simples a muitos equipamentos                              |
| QUIC (HTTP/3)     | 443                | Implementa as próprias garantias no espaço do usuário                |
| Voz e vídeo (RTP) | dinâmicas          | Prefere perda a atraso                                               |

## Confiabilidade sobre UDP

Se uma aplicação precisa de entrega confiável usando UDP, ela mesma implementa confirmações e retransmissões. O DNS, por exemplo, reenvia a consulta se não recebe resposta dentro de um tempo. O QUIC vai além e implementa entrega confiável, controle de congestionamento e cifragem completos.

## Exemplo: o que acontece numa perda

Um cliente envia 10 datagramas UDP e o terceiro se perde. O receptor recebe 9 datagramas — 1, 2, 4, 5... — e o UDP não avisa ninguém. Se a aplicação precisar do terceiro, ela deve detectar a ausência e pedir de novo.

::: lab tcp-udp

## Relação com cibersegurança

- Como não há handshake, o endereço de origem de um datagrama UDP pode ser forjado com facilidade. Isso permite **ataques de reflexão e amplificação**: o atacante envia consultas pequenas com o IP da vítima como origem a servidores que respondem com mensagens grandes.
- Varreduras UDP são lentas e ambíguas: ausência de resposta pode significar porta aberta, filtrada ou perda.
- Firewalls com estado acompanham "pseudoconexões" UDP por tempo, já que não há sinal de encerramento.

## Aplicação no NetAtlas

O traceroute do NetAtlas, em **Rotas**, envia datagramas UDP com TTL crescente. Em **Análise de pacotes**, o filtro de protocolo UDP isola esse tráfego num arquivo PCAP autorizado.

## Perguntas de revisão

Q: Quanto mede o cabeçalho UDP?
A: 8 bytes: portas de origem e destino, comprimento e checksum, 16 bits cada.

Q: O UDP avisa o remetente quando um datagrama se perde?
A: Não. Detectar e tratar perdas é responsabilidade da aplicação.

Q: Por que o checksum UDP é obrigatório em IPv6?
A: Porque o cabeçalho IPv6 não tem checksum, e o UDP precisa proteger os endereços por meio do pseudo-cabeçalho.
