---
acronym: QUIC
name: QUIC
category: transport
kind: Protocolo de transporte padronizado pela IETF, executado sobre UDP e com TLS 1.3 integrado
layer: Transporte (4), sobre UDP
purpose: Oferecer fluxos confiáveis e multiplexados, com cifragem obrigatória, estabelecimento rápido e migração de conexão.
transport: UDP
ports: Usa portas UDP; para HTTP/3, por convenção, a porta UDP 443
related: [udp, tls, http, https, tcp]
refs: [rfc9000, rfc9001, rfc9002, rfc9114]
labs: [tcp-udp, tls]
tools: [services]
articles: [transport/quic, application/http, transport/tcp-vs-udp]
keywords:
  [quic, http/3, udp, tls 1.3, fluxo, stream, 0-rtt, connection id, migração]
---

## Funcionamento

O QUIC combina o handshake de transporte e o do TLS 1.3 numa única troca (1 RTT, ou 0-RTT na retomada). Depois disso, quase todo o cabeçalho e todos os dados são cifrados. Dados de vários fluxos independentes viajam em quadros dentro dos pacotes; uma perda atrasa apenas o fluxo afetado. A conexão é identificada por Connection IDs, o que permite continuar após mudança de endereço IP ou porta.

## Tipos de pacotes e quadros

| Elemento                             | Função                                                  |
| ------------------------------------ | ------------------------------------------------------- |
| Pacote Initial                       | Primeiro voo do handshake                               |
| Pacote Handshake                     | Restante do handshake TLS                               |
| Pacote 0-RTT                         | Dados antecipados na retomada                           |
| Pacotes 1-RTT (cabeçalho curto)      | Dados da aplicação após o handshake                     |
| Quadros STREAM, ACK, CRYPTO e outros | Dados de fluxos, confirmações, mensagens TLS e controle |

## Exemplo de comunicação

Um navegador que sabe que o servidor oferece HTTP/3 envia um pacote Initial para a porta UDP 443 com o ClientHello. O servidor responde com seu handshake; em seguida as requisições HTTP/3 seguem, cada uma em seu fluxo, no mesmo conjunto de pacotes cifrados. Se a rede bloquear UDP, o navegador recorre a HTTP/2 sobre TCP.

## Características de segurança

A cifragem é obrigatória e cobre a maior parte dos metadados de transporte, o que protege a privacidade e impede interferência de intermediários, mas reduz a visibilidade de ferramentas de monitoramento. Dados 0-RTT podem ser repetidos por um atacante e só devem carregar operações idempotentes. O protocolo limita o tamanho das respostas a endereços ainda não validados, para não servir de amplificador.
