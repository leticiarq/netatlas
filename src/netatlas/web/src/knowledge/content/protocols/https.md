---
acronym: HTTPS
name: HTTP sobre TLS
category: application
kind: Não é um protocolo separado; é o HTTP transportado dentro de uma sessão TLS (ou do QUIC, no HTTP/3)
layer: Aplicação (7), sobre TLS
purpose: Proteger a comunicação HTTP com confidencialidade, integridade e autenticação do servidor por certificado.
transport: TLS sobre TCP no HTTP/1.1 e no HTTP/2; QUIC (com TLS 1.3 integrado) sobre UDP no HTTP/3
ports: 443 (TCP, e UDP para HTTP/3), por convenção
sequence: tls
related: [http, tls, tcp, quic, dns]
refs: [rfc9110, rfc9846, rfc5280, rfc6797, rfc8996]
labs: [tls, http, real-tls, real-http]
tools: [services, security]
articles: [application/https, security/tls, security/certificados-e-pki]
keywords: [https, http seguro, tls, certificado, cadeado, hsts, porta 443, sni]
---

## Funcionamento

O cliente abre a conexão de transporte, executa o handshake TLS verificando o certificado do servidor contra o nome acessado e, então, troca mensagens HTTP normais dentro do canal cifrado. As mensagens HTTP são idênticas às do HTTP sem TLS; o que muda é a proteção do transporte.

## Etapas e mensagens

| Etapa      | Mensagens                                             |
| ---------- | ----------------------------------------------------- |
| Transporte | Handshake TCP (ou QUIC)                               |
| Segurança  | ClientHello, ServerHello, certificado, Finished (TLS) |
| Aplicação  | Requisições e respostas HTTP, cifradas                |

## Exemplo de comunicação

```text
TCP   cliente -> www.example.com:443   SYN / SYN-ACK / ACK
TLS   ClientHello (SNI www.example.com) / ServerHello / certificado / Finished
HTTP  GET / HTTP/1.1 (cifrado)  ->  HTTP/1.1 200 OK (cifrado)
```

## Características de segurança

O HTTPS autentica o servidor e protege o conteúdo, mas não avalia a honestidade do site nem esconde metadados como IPs e, em geral, o nome do servidor no SNI. A proteção depende de o cliente rejeitar certificados inválidos. HSTS evita que o primeiro acesso ocorra em claro. Versões TLS 1.0 e 1.1 devem estar desativadas.
