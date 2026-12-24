---
title: Aplicações de rede e comunicação entre processos
summary: Como aplicações em hosts diferentes conversam — processos, sockets, portas, escolha do transporte e o que cada aplicação exige da rede.
order: 1
level: Iniciante
keywords:
  [
    aplicação,
    application,
    processo,
    process,
    socket,
    porta,
    port,
    api,
    cliente,
    servidor,
    requisitos,
    transporte,
  ]
protocols: [http, dns, smtp, tcp, udp, quic]
labs: [tcp-udp, real-tcp]
tools: [services]
refs: [kurose, bonaventure, rfc6335, iana-ports, rfc1122]
---

## Definição

Uma **aplicação de rede** é um programa distribuído: partes dele executam em hosts diferentes e trocam mensagens pela rede. O navegador e o servidor web, o cliente de e-mail e o servidor de correio, o aplicativo de mensagens e seus servidores são exemplos.

Quem escreve a aplicação define o **protocolo de aplicação**: tipos de mensagem (requisição, resposta), sintaxe dos campos, significado e regras de quando enviar cada mensagem. Protocolos abertos, como HTTP e SMTP, são especificados em RFCs; outros são proprietários.

## Processos e sockets

Programas em execução são **processos**. Na mesma máquina, processos se comunicam pelo sistema operacional; em máquinas diferentes, trocam mensagens pela rede.

O **socket** é a interface entre o processo e a camada de transporte — a "porta da casa" do processo. A aplicação controla tudo do lado de cá do socket; do lado de lá, só escolhe o protocolo de transporte e alguns parâmetros.

Para que uma mensagem chegue ao processo certo, é preciso saber:

- o **endereço IP** do host de destino;
- o **número de porta** que identifica o socket naquele host.

Servidores usam portas conhecidas por convenção (registro da IANA): 80 para HTTP, 443 para HTTPS, 25 para SMTP entre servidores. Clientes normalmente recebem do sistema operacional uma **porta efêmera**, escolhida dinamicamente.

## O que as aplicações exigem do transporte

| Aplicação                              | Perda tolerável? | Exige vazão?                | Sensível a atraso?            |
| -------------------------------------- | ---------------- | --------------------------- | ----------------------------- |
| Transferência de arquivos, e-mail, Web | Não              | Elástica (usa o que houver) | Pouco                         |
| Voz e vídeo em tempo real              | Alguma           | Sim, mínima                 | Sim, dezenas a centenas de ms |
| Streaming de vídeo gravado             | Alguma           | Sim                         | Moderado (há buffer)          |
| Jogos interativos                      | Alguma           | Baixa                       | Sim                           |
| Mensagens instantâneas                 | Não              | Elástica                    | Moderado                      |

## Escolhendo o transporte

A Internet oferece dois serviços de transporte básicos:

- **TCP:** orientado à conexão, entrega confiável e ordenada, controle de fluxo e de congestionamento. Usado por HTTP/1.1 e HTTP/2, SMTP, SSH, IMAP.
- **UDP:** sem conexão, sem garantias, cabeçalho mínimo. Usado por DNS (na maioria das consultas), DHCP, NTP, SNMP e por protocolos que implementam suas próprias garantias, como o **QUIC**, base do HTTP/3.

Nem a Web usa apenas TCP: o HTTP/3 roda sobre QUIC, que roda sobre UDP. E nenhum dos dois oferece garantias de tempo ou de vazão; aplicações em tempo real se adaptam às condições da rede.

## Segurança na aplicação

Nem TCP nem UDP cifram dados. Para confidencialidade e integridade, as aplicações usam **TLS** sobre TCP (HTTPS, IMAPS, SMTP com STARTTLS) ou o QUIC, que já incorpora o TLS 1.3. Ver [HTTPS](#learning/application/https).

## Exemplo técnico: um socket TCP em ação

```text
cliente 192.0.2.10:51544  ->  servidor 198.51.100.20:443
```

O par (IP de origem, porta de origem, IP de destino, porta de destino), junto com o protocolo, identifica unicamente a conexão. Por isso um servidor atende milhares de clientes na mesma porta 443: cada conexão tem uma combinação diferente.

## Relação com cibersegurança

Cada porta aberta num servidor é um ponto de entrada. Fechar serviços desnecessários reduz a **superfície de ataque**. Porém, uma porta acessível não indica, sozinha, uma vulnerabilidade: indica que há um processo aceitando conexões, cuja segurança depende da versão, da configuração e da autenticação.

## Aplicação no NetAtlas

A ferramenta **Serviços e protocolos** abre uma conexão TCP com uma porta de um destino autorizado e informa se ela foi aceita, recusada ou se esgotou o tempo.

::: experiment tcp

## Perguntas de revisão

Q: O que identifica o processo de destino de uma mensagem?
A: O endereço IP do host e o número da porta do socket.

Q: Por que um servidor consegue atender muitos clientes na mesma porta?
A: Porque cada conexão é identificada pela combinação completa de endereços e portas de origem e de destino.

Q: Toda aplicação web usa TCP?
A: Não. HTTP/3 usa QUIC, que roda sobre UDP.
