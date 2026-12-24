---
acronym: TLS
name: Transport Layer Security
category: security
kind: Protocolo de segurança entre o transporte e a aplicação
layer: Entre transporte (4) e aplicação (7)
purpose: Criar um canal autenticado e cifrado entre duas aplicações, protegendo confidencialidade e integridade dos dados.
transport: TCP; no QUIC, o handshake TLS 1.3 é integrado ao transporte sobre UDP
ports: Herda a porta do protocolo protegido, por convenção: 443 (HTTPS), 853 (DNS sobre TLS), 993 (IMAPS), 995 (POP3S), 465 (submissão de e-mail)
sequence: tls
related: [https, tcp, quic, smtp, imap, pop3, dns]
refs: [rfc9846, rfc8446, rfc8996, rfc5280, rfc9001]
labs: [tls, real-tls]
tools: [security, services]
articles: [security/tls, security/certificados-e-pki, security/criptografia, application/https]
keywords: [tls, ssl, handshake, certificado, tls 1.3, tls 1.2, cifra, sni, alpn, ecdhe, aead]
---

## Funcionamento

No TLS 1.3 (RFC 9846, que substituiu a RFC 8446), o cliente envia ClientHello com suítes e a parte pública da troca de chaves; o servidor responde com ServerHello e sua parte, e daí em diante o handshake segue cifrado: o servidor envia o certificado, uma assinatura que prova possuir a chave privada e a mensagem Finished. O cliente verifica cadeia, nome e datas e envia seu Finished. Os dados da aplicação passam então por cifragem autenticada.

## Tipos de mensagens

| Mensagem                        | Função                                           |
| ------------------------------- | ------------------------------------------------ |
| ClientHello / ServerHello       | Negociar versão, suíte e troca de chaves         |
| EncryptedExtensions             | Parâmetros adicionais, já cifrados               |
| Certificate / CertificateVerify | Identidade do servidor e prova de posse da chave |
| Finished                        | Confirmação de integridade de todo o handshake   |
| Alert                           | Erros e encerramento                             |
| Application Data                | Dados da aplicação cifrados                      |

## Exemplo de comunicação

```text
ClientHello   versões: 1.3, 1.2   SNI: www.example.com   key_share
ServerHello   versão: 1.3   suíte: TLS_AES_128_GCM_SHA256   key_share
{Certificate, CertificateVerify, Finished}   (cifrados)
{Finished}
[Application Data]
```

## Características de segurança

A segurança depende da verificação correta do certificado pelo cliente e da desativação de versões obsoletas (TLS 1.0 e 1.1). O TLS 1.3 usa apenas troca de chaves efêmera, garantindo sigilo futuro. Metadados como IPs, portas e volumes continuam visíveis. Certificados expirados ou com nome divergente são causas comuns de falha.
