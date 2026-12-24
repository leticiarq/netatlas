---
title: HTTP — o protocolo da Web
summary: Requisições e respostas, métodos, códigos de status, cabeçalhos, conexões persistentes e as diferenças entre HTTP/1.1, HTTP/2 e HTTP/3.
order: 4
level: Intermediário
keywords:
  [
    http,
    hypertext transfer protocol,
    web,
    requisição,
    request,
    resposta,
    response,
    método,
    get,
    post,
    status,
    200,
    404,
    500,
    cabeçalho,
    header,
    http/1.1,
    http/2,
    http/3,
    quic,
    url,
  ]
protocols: [http, https, tcp, quic, tls]
labs: [http, real-http]
tools: [services]
refs:
  [
    kurose,
    rfc9110,
    rfc9111,
    rfc9112,
    rfc9113,
    rfc9114,
    mdn-http,
    mdn-http-overview,
  ]
---

## Definição

O **HTTP** (Hypertext Transfer Protocol) é o protocolo de aplicação da Web. É um protocolo **requisição-resposta**: o cliente (navegador, aplicativo, script) envia uma requisição; o servidor devolve uma resposta. Também é **sem estado** (stateless): cada requisição é independente, e o servidor não precisa lembrar das anteriores.

A semântica — métodos, status, cabeçalhos — é a mesma em todas as versões (RFC 9110). O que muda entre HTTP/1.1, HTTP/2 e HTTP/3 é como as mensagens são transportadas.

## Recursos e URLs

Cada recurso é identificado por uma **URL**:

```text
https://www.example.com:443/produtos/lista?pagina=2
esquema  host            porta caminho        consulta
```

O esquema `http` usa por convenção a porta 80; `https`, a porta 443.

## Mensagens

Requisição HTTP/1.1, em texto:

```http
GET /produtos/lista?pagina=2 HTTP/1.1
Host: www.example.com
Accept: text/html
User-Agent: exemplo/1.0
```

Resposta:

```http
HTTP/1.1 200 OK
Content-Type: text/html; charset=utf-8
Content-Length: 5120
Cache-Control: max-age=300

(corpo com 5120 bytes)
```

Cabeçalhos e corpo são separados por uma linha em branco.

::: diagram sequence http

## Métodos

| Método  | Uso                             | Seguro? | Idempotente?        |
| ------- | ------------------------------- | ------- | ------------------- |
| GET     | Obter um recurso                | Sim     | Sim                 |
| HEAD    | Como GET, só cabeçalhos         | Sim     | Sim                 |
| POST    | Enviar dados para processamento | Não     | Não                 |
| PUT     | Criar ou substituir um recurso  | Não     | Sim                 |
| DELETE  | Remover um recurso              | Não     | Sim                 |
| PATCH   | Alterar parte de um recurso     | Não     | Não necessariamente |
| OPTIONS | Consultar opções de comunicação | Sim     | Sim                 |

**Seguro** significa que não altera o estado do servidor; **idempotente**, que repetir tem o mesmo efeito de executar uma vez. Isso importa para retransmissões automáticas.

## Códigos de status

| Classe | Significado      | Exemplos                                                                                 |
| ------ | ---------------- | ---------------------------------------------------------------------------------------- |
| 1xx    | Informativo      | 101 Switching Protocols                                                                  |
| 2xx    | Sucesso          | 200 OK, 201 Created, 204 No Content                                                      |
| 3xx    | Redirecionamento | 301 Moved Permanently, 302 Found, 304 Not Modified                                       |
| 4xx    | Erro do cliente  | 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 429 Too Many Requests   |
| 5xx    | Erro do servidor | 500 Internal Server Error, 502 Bad Gateway, 503 Service Unavailable, 504 Gateway Timeout |

Um 404 prova que o servidor está no ar e respondeu: o recurso pedido é que não existe. Um 502 ou 504 normalmente vem de um proxy que não conseguiu falar com o servidor de trás.

::: lab http

## Conexões e versões

| Versão   | Transporte                | Principal característica                                                               |
| -------- | ------------------------- | -------------------------------------------------------------------------------------- |
| HTTP/1.0 | TCP                       | Uma conexão por requisição                                                             |
| HTTP/1.1 | TCP                       | Conexões persistentes; mensagens em texto; uma resposta por vez por conexão            |
| HTTP/2   | TCP (na prática, com TLS) | Mensagens binárias; vários fluxos multiplexados numa conexão; compressão de cabeçalhos |
| HTTP/3   | QUIC sobre UDP            | Fluxos independentes no transporte; TLS 1.3 integrado; estabelecimento mais rápido     |

### Por que HTTP/2 e HTTP/3

No HTTP/1.1, uma resposta lenta bloqueia as seguintes na mesma conexão (**bloqueio de cabeça de fila**), e navegadores abriam várias conexões em paralelo para contornar isso. O HTTP/2 multiplexa vários fluxos numa conexão, mas, como o TCP entrega bytes estritamente em ordem, a perda de um único segmento ainda atrasa todos os fluxos. O HTTP/3 resolve isso usando o **QUIC**, em que cada fluxo é entregue de forma independente. O QUIC roda sobre **UDP** — portanto, nem toda comunicação HTTP usa TCP.

## Relação com cibersegurança

- HTTP puro transmite tudo em texto claro, inclusive senhas e cookies; use **HTTPS**.
- Métodos e cabeçalhos são entrada não confiável: aplicações devem validá-los.
- Códigos de status revelam informação; servidores bem configurados não expõem detalhes internos em páginas de erro.
- Muitos ataques web (injeção, XSS, CSRF) acontecem dentro de requisições HTTP válidas; filtros de porta não os detectam.

## Aplicação no NetAtlas

A ferramenta **Serviços e protocolos** faz uma requisição HTTP real a um destino autorizado e mostra cada etapa: resolução DNS, conexão TCP, handshake TLS (para HTTPS), status e redirecionamentos.

::: experiment http

## Perguntas de revisão

Q: Um servidor que responde 404 está fora do ar?
A: Não. Ele respondeu; o recurso pedido é que não foi encontrado.

Q: Qual a diferença essencial entre HTTP/2 e HTTP/3?
A: O HTTP/2 roda sobre TCP; o HTTP/3 roda sobre QUIC, que usa UDP e entrega cada fluxo de forma independente.

Q: Por que é importante saber se um método é idempotente?
A: Porque requisições idempotentes podem ser repetidas com segurança após uma falha, sem efeitos duplicados.
