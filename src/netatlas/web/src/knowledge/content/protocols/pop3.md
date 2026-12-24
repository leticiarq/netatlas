---
acronym: POP3
name: Post Office Protocol versão 3
category: application
kind: Protocolo da camada de aplicação para acesso a caixa postal por download
layer: Aplicação (7)
purpose: Permitir que o cliente baixe as mensagens da caixa postal e, normalmente, as apague do servidor.
transport: TCP
ports: 110 (TCP), por convenção; 995 com TLS implícito
related: [tcp, tls, imap, smtp]
refs: [rfc1939, rfc8314]
labs: [real-tcp]
tools: [services]
articles: [application/correio-eletronico]
keywords: [pop3, pop, e-mail, caixa postal, download, porta 110, porta 995]
---

## Funcionamento

A sessão tem três estados. Na autorização, o cliente se identifica. Na transação, lista, baixa e marca mensagens para exclusão. Na atualização, disparada por QUIT, o servidor remove as mensagens marcadas. Não há pastas nem sincronização entre dispositivos.

## Comandos e respostas

| Comando     | Função                              |
| ----------- | ----------------------------------- |
| USER / PASS | Autenticação                        |
| STAT / LIST | Quantidade e tamanhos das mensagens |
| RETR n      | Baixar a mensagem n                 |
| DELE n      | Marcar para exclusão                |
| QUIT        | Encerrar e aplicar exclusões        |

Respostas começam com +OK ou -ERR.

## Exemplo de comunicação

```text
servidor  +OK POP3 pronto
cliente   USER bruno
servidor  +OK
cliente   PASS ********
servidor  +OK 2 mensagens
cliente   RETR 1
servidor  +OK 1840 octetos ... .
cliente   DELE 1
cliente   QUIT
```

## Características de segurança

Na porta 110 sem TLS, senha e mensagens trafegam em claro. Use a porta 995 com TLS implícito. Como as mensagens costumam ser apagadas do servidor, a cópia local passa a ser a única: proteja e faça cópias de segurança do dispositivo.
