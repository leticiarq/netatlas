---
acronym: IMAP
name: Internet Message Access Protocol
category: application
kind: Protocolo da camada de aplicação para acesso e sincronização de caixas postais no servidor
layer: Aplicação (7)
purpose: Permitir que vários clientes leiam, organizem e pesquisem mensagens mantidas no servidor.
transport: TCP
ports: 143 (TCP), por convenção; 993 com TLS implícito
related: [tcp, tls, pop3, smtp]
refs: [rfc9051, rfc8314]
labs: [real-tcp]
tools: [services]
articles: [application/correio-eletronico]
keywords:
  [imap, e-mail, caixa postal, pastas, sincronização, porta 143, porta 993]
---

## Funcionamento

As mensagens permanecem no servidor, organizadas em pastas. O cliente seleciona uma pasta, baixa cabeçalhos ou partes das mensagens e altera indicadores como lida ou respondida; outros clientes veem o mesmo estado. Cada comando leva uma etiqueta, e a resposta final repete a etiqueta, permitindo comandos em andamento simultâneos.

## Comandos e respostas

| Comando              | Função                    |
| -------------------- | ------------------------- |
| LOGIN / AUTHENTICATE | Autenticação              |
| LIST                 | Listar pastas             |
| SELECT               | Abrir uma pasta           |
| FETCH                | Obter mensagens ou partes |
| STORE                | Alterar indicadores       |
| SEARCH               | Pesquisar no servidor     |
| IDLE                 | Aguardar novidades        |
| LOGOUT               | Encerrar                  |

Respostas finais: OK, NO (falha) ou BAD (comando inválido).

## Exemplo de comunicação

```text
servidor  * OK IMAP4rev2 pronto
cliente   a1 LOGIN bruno ********
servidor  a1 OK
cliente   a2 SELECT INBOX
servidor  * 12 EXISTS
servidor  a2 OK [READ-WRITE]
cliente   a3 FETCH 12 (FLAGS BODY[HEADER.FIELDS (SUBJECT)])
servidor  a3 OK
```

## Características de segurança

Use a porta 993 com TLS implícito. Como a caixa fica no servidor, contas comprometidas expõem todo o histórico: use senhas fortes, autenticação adicional quando o provedor oferecer e senhas específicas por aplicativo.
