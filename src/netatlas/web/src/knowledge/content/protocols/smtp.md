---
acronym: SMTP
name: Simple Mail Transfer Protocol
category: application
kind: Protocolo da camada de aplicação para envio e retransmissão de e-mail
layer: Aplicação (7)
purpose: Transferir mensagens de correio do cliente para o servidor de submissão e entre servidores de correio.
transport: TCP
ports: 25 entre servidores; 587 para submissão com STARTTLS; 465 para submissão com TLS implícito, por convenção
related: [tcp, tls, dns, imap, pop3]
refs: [rfc5321, rfc6409, rfc8314]
labs: [real-tcp, real-dns]
tools: [services]
articles:
  [
    application/correio-eletronico,
    application/dns,
    security/seguranca-de-protocolos,
  ]
keywords:
  [
    smtp,
    e-mail,
    correio,
    envio,
    mx,
    starttls,
    submissão,
    porta 25,
    porta 587,
    porta 465,
    spf,
    dkim,
    dmarc,
  ]
---

## Funcionamento

O cliente de e-mail envia a mensagem ao servidor de submissão, autenticando-se. Esse servidor consulta o registro MX do domínio de destino no DNS e entrega a mensagem ao servidor do destinatário pela porta 25. O SMTP só envia: a leitura da caixa postal usa IMAP ou POP3. Comandos e respostas são linhas de texto; respostas têm códigos de três dígitos.

## Comandos e respostas

| Comando             | Função                                |
| ------------------- | ------------------------------------- |
| EHLO                | Identificar-se e listar extensões     |
| STARTTLS            | Iniciar TLS na mesma conexão          |
| AUTH                | Autenticar (na submissão)             |
| MAIL FROM / RCPT TO | Remetente e destinatários do envelope |
| DATA                | Enviar cabeçalhos e corpo             |
| QUIT                | Encerrar                              |

## Exemplo de comunicação

```text
servidor  220 mx.example.net ESMTP
cliente   EHLO mail.example.com
servidor  250-STARTTLS
cliente   MAIL FROM:<ana@example.com>
servidor  250 OK
cliente   RCPT TO:<bruno@example.net>
servidor  250 OK
cliente   DATA
servidor  354 Envie a mensagem; termine com uma linha contendo apenas "."
servidor  250 Mensagem aceita
```

## Características de segurança

O SMTP original não autentica o remetente: o endereço From pode ser forjado. SPF, DKIM e DMARC permitem verificar a origem. STARTTLS entre servidores é oportunista e pode ser removido por um atacante no caminho; na submissão, prefira TLS implícito (465) ou STARTTLS obrigatório. Servidores abertos para retransmissão são explorados para spam.
