---
acronym: HTTP
name: Hypertext Transfer Protocol
category: application
kind: Protocolo da camada de aplicação, requisição-resposta e sem estado
layer: Aplicação (7)
purpose: Transferir recursos da Web e de APIs entre clientes e servidores, com métodos, códigos de status e cabeçalhos.
transport: TCP no HTTP/1.1 e no HTTP/2; QUIC sobre UDP no HTTP/3
ports: 80 para http, por convenção (443 quando protegido por TLS, ver HTTPS)
sequence: http
related: [https, tls, tcp, quic, dns]
refs: [rfc9110, rfc9111, rfc9112, rfc9113, rfc9114, rfc6265]
labs: [http, real-http]
tools: [services]
articles:
  [
    application/http,
    application/https,
    application/cookies-sessoes-e-cache,
    application/proxies-e-cdn,
  ]
keywords:
  [
    http,
    web,
    requisição,
    resposta,
    método,
    get,
    post,
    status,
    200,
    301,
    404,
    500,
    cabeçalho,
    http/1.1,
    http/2,
    http/3,
  ]
---

## Funcionamento

O cliente envia uma requisição com método, alvo, cabeçalhos e, às vezes, um corpo; o servidor devolve uma resposta com código de status, cabeçalhos e corpo. Cada requisição é independente; o estado entre requisições é mantido por cookies e outros mecanismos. A semântica é a mesma em todas as versões: HTTP/1.1 usa mensagens de texto numa conexão TCP, HTTP/2 multiplexa fluxos binários numa conexão TCP e HTTP/3 usa fluxos do QUIC.

## Tipos de mensagens

| Requisição (métodos) | Resposta (classes de status) |
| -------------------- | ---------------------------- |
| GET, HEAD            | 1xx informativo              |
| POST                 | 2xx sucesso                  |
| PUT, PATCH           | 3xx redirecionamento         |
| DELETE               | 4xx erro do cliente          |
| OPTIONS              | 5xx erro do servidor         |

## Exemplo de comunicação

```http
GET /status HTTP/1.1
Host: www.example.com

HTTP/1.1 301 Moved Permanently
Location: https://www.example.com/status
```

O servidor redireciona a requisição em claro para a versão HTTPS.

## Características de segurança

Sem TLS, todo o conteúdo — incluindo credenciais e cookies — trafega em claro e pode ser alterado no caminho. Use HTTPS com HSTS. Requisições são entrada não confiável e precisam de validação; códigos de status e páginas de erro não devem revelar detalhes internos.
