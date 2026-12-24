---
title: TCP versus UDP — como escolher
summary: Comparação lado a lado, critérios de escolha, mitos comuns e exemplos de aplicações reais que usam cada protocolo.
order: 8
level: Iniciante
keywords:
  [
    tcp vs udp,
    comparação,
    comparison,
    confiável,
    não confiável,
    conexão,
    latência,
    streaming,
    jogos,
    voip,
    dns,
    escolha,
  ]
protocols: [tcp, udp, quic, dns, http]
labs: [tcp-udp, real-tcp]
tools: [services, packets]
refs: [kurose, rfc9293, rfc768, rfc9000]
---

## A pergunta certa

Não existe protocolo melhor em absoluto. A pergunta é: **o que a aplicação precisa e o que ela pode tolerar?** Garantias custam tempo e estado; ausência de garantias exige que a aplicação lide com perdas.

## Comparação

| Característica                       | TCP                             | UDP                                      |
| ------------------------------------ | ------------------------------- | ---------------------------------------- |
| Conexão                              | Sim, com handshake de três vias | Não                                      |
| Entrega                              | Confiável, com retransmissão    | Sem garantia                             |
| Ordem                                | Garantida                       | Não garantida                            |
| Limites de mensagem                  | Não preserva (fluxo de bytes)   | Preserva (cada datagrama é uma mensagem) |
| Controle de fluxo e congestionamento | Sim                             | Não                                      |
| Cabeçalho                            | 20 a 60 bytes                   | 8 bytes                                  |
| Estado no servidor                   | Por conexão                     | Nenhum                                   |
| Broadcast e multicast                | Não                             | Sim                                      |
| Primeiro byte de dados               | Após 1 RTT de handshake         | Imediato                                 |

::: lab tcp-udp

## Critérios de escolha

Use **TCP** quando:

- cada byte importa e precisa chegar na ordem (arquivos, páginas, e-mail, bancos de dados);
- a aplicação não quer implementar confiabilidade.

Use **UDP** quando:

- dados velhos perdem o valor (voz, vídeo ao vivo, jogos);
- as trocas são curtas, de uma pergunta e uma resposta (DNS, NTP);
- é preciso broadcast ou multicast (DHCP, descoberta de serviços);
- a aplicação implementa garantias próprias, sob medida (QUIC).

## Exemplos reais

| Aplicação                      | Transporte                          | Observação                             |
| ------------------------------ | ----------------------------------- | -------------------------------------- |
| Navegação HTTP/1.1 e HTTP/2    | TCP                                 | Com TLS para HTTPS                     |
| Navegação HTTP/3               | UDP                                 | Via QUIC                               |
| DNS                            | UDP, com TCP para respostas grandes | Ambos na porta 53                      |
| E-mail (SMTP, IMAP)            | TCP                                 |                                        |
| Acesso remoto (SSH)            | TCP                                 |                                        |
| Chamadas de voz e vídeo        | Em geral UDP                        | Toleram perda, não atraso              |
| Streaming de vídeo sob demanda | Em geral TCP (HTTP)                 | Buffer de reprodução absorve variações |
| Sincronização de relógio (NTP) | UDP                                 |                                        |

## Mitos comuns

- **"UDP é mais rápido."** Ele não tem atraso de conexão nem freia por congestionamento, mas não faz os bits viajarem mais depressa. Numa rede ociosa, uma transferência TCP longa alcança praticamente a mesma vazão.
- **"UDP perde pacotes."** Quem perde pacotes é a rede. O UDP apenas não recupera as perdas.
- **"TCP garante entrega."** Garante entrega **ou** aviso de falha: se a rede estiver interrompida, a conexão expira com erro.
- **"Streaming sempre usa UDP."** Grande parte do streaming sob demanda usa HTTP sobre TCP.

## Relação com cibersegurança

O handshake do TCP dificulta falsificar o endereço de origem em conexões completas, enquanto o UDP é usado em ataques de reflexão. Firewalls com estado tratam os dois de forma diferente: o TCP tem início e fim explícitos; o UDP depende de tempos de inatividade.

## Aplicação no NetAtlas

O NetAtlas testa portas **TCP** em **Serviços e protocolos**. Não há teste genérico de porta UDP, porque a ausência de resposta UDP é ambígua: pode significar porta aberta, filtrada ou perda. A consulta DNS do NetAtlas é um exemplo de serviço UDP testado com o próprio protocolo de aplicação.

## Perguntas de revisão

Q: Por que o DNS usa UDP na maioria das consultas?
A: Porque cada consulta é uma pergunta e uma resposta curtas; o handshake do TCP dobraria o tempo.

Q: Por que uma chamada de voz prefere UDP?
A: Porque um trecho de áudio que chega atrasado por retransmissão já não serve; é melhor perdê-lo e seguir.

Q: Por que testar uma porta UDP é menos conclusivo do que testar uma porta TCP?
A: Porque sem handshake a falta de resposta não distingue porta aberta, filtrada ou perda.
