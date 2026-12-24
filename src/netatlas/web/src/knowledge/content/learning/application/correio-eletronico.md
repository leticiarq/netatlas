---
title: Correio eletrônico — SMTP, POP3 e IMAP
summary: O caminho de um e-mail do remetente ao destinatário, o papel de cada protocolo, portas convencionais, STARTTLS e mecanismos contra falsificação.
order: 8
level: Intermediário
keywords:
  [
    email,
    e-mail,
    correio,
    smtp,
    pop3,
    imap,
    mx,
    mta,
    mua,
    submissão,
    submission,
    starttls,
    spf,
    dkim,
    dmarc,
    porta 25,
    porta 587,
    porta 993,
  ]
protocols: [smtp, pop3, imap, dns, tls, tcp]
labs: [dns, real-dns]
tools: [services]
refs: [kurose, rfc5321, rfc6409, rfc1939, rfc9051, rfc8314, rfc1035]
---

## Componentes

O correio eletrônico envolve três tipos de participante:

- **Agente de usuário (MUA):** o programa ou aplicativo em que a pessoa lê e escreve mensagens.
- **Servidor de correio (MTA):** guarda as caixas postais e transfere mensagens entre domínios.
- **Protocolos:** SMTP para enviar e transferir; POP3 ou IMAP para ler a caixa postal.

O correio é **assíncrono**: o destinatário não precisa estar conectado quando a mensagem é enviada.

## O caminho de uma mensagem

1. Ana escreve no seu cliente e o envia ao servidor de submissão do seu provedor (SMTP, porta 587, com autenticação e TLS).
2. O servidor de Ana consulta o **registro MX** do domínio de Bruno no DNS.
3. O servidor de Ana entrega a mensagem ao servidor de Bruno por **SMTP na porta 25**.
4. A mensagem fica na caixa postal de Bruno.
5. Bruno lê com **IMAP** ou **POP3**, normalmente sobre TLS.

Note que o SMTP **empurra** mensagens (push), enquanto POP3 e IMAP **puxam** (pull).

## SMTP

Protocolo em texto, sobre TCP, com comandos e respostas numeradas:

```text
S: 220 mail.example.org ESMTP
C: EHLO mail.example.com
S: 250-mail.example.org
S: 250 STARTTLS
C: STARTTLS
S: 220 pronto para TLS
   (handshake TLS; o diálogo recomeça cifrado)
C: MAIL FROM:<ana@example.com>
S: 250 OK
C: RCPT TO:<bruno@example.org>
S: 250 OK
C: DATA
S: 354 termine com uma linha contendo só um ponto
C: (cabeçalhos e corpo)
C: .
S: 250 mensagem aceita
C: QUIT
```

O endereço em `MAIL FROM` (envelope) não precisa coincidir com o campo `From:` exibido ao leitor — origem de muita falsificação.

## POP3 e IMAP

| Característica          | POP3                                   | IMAP                        |
| ----------------------- | -------------------------------------- | --------------------------- |
| Modelo                  | Baixar e, em geral, apagar do servidor | Mensagens ficam no servidor |
| Pastas no servidor      | Não                                    | Sim                         |
| Vários dispositivos     | Difícil manter sincronizados           | Sincronização natural       |
| Porta com TLS implícito | 995                                    | 993                         |
| Porta sem TLS (legado)  | 110                                    | 143                         |

## Portas convencionais

| Uso                                   | Porta |
| ------------------------------------- | ----- |
| Transferência entre servidores (SMTP) | 25    |
| Submissão pelo cliente, com STARTTLS  | 587   |
| Submissão com TLS implícito           | 465   |
| IMAP com TLS implícito                | 993   |
| POP3 com TLS implícito                | 995   |

A RFC 8314 recomenda TLS implícito para acesso e submissão. Portas são convenções; um administrador pode usar outras.

## Combatendo a falsificação

O SMTP original não autentica o remetente. Mecanismos publicados em registros DNS TXT complementam o protocolo:

- **SPF:** lista quais servidores podem enviar em nome do domínio.
- **DKIM:** assinatura digital nos cabeçalhos, com chave pública no DNS.
- **DMARC:** política que diz o que fazer quando SPF ou DKIM falham e para onde enviar relatórios.

## Relação com cibersegurança

O e-mail é o principal vetor de **phishing**. Servidores mal configurados como **relay aberto** encaminham mensagens de qualquer um e acabam em listas de bloqueio. Protocolos sem TLS expõem senhas. Verificar SPF, DKIM e DMARC de um domínio que você administra é uma boa prática.

## Aplicação no NetAtlas

Use a consulta DNS de **Serviços e protocolos** com os tipos **MX** e **TXT** num domínio autorizado para ver os servidores de correio e as políticas publicadas.

::: experiment dns

## Perguntas de revisão

Q: Qual protocolo transfere e-mail entre servidores?
A: O SMTP, em geral na porta 25.

Q: Como o servidor do remetente descobre o servidor do destinatário?
A: Consultando o registro MX do domínio do destinatário no DNS.

Q: Por que IMAP é preferível a POP3 para quem usa vários dispositivos?
A: Porque mantém as mensagens e pastas no servidor, sincronizando todos os dispositivos.
