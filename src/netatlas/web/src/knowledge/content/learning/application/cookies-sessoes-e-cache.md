---
title: Cookies, sessões e cache HTTP
summary: Como um protocolo sem estado mantém usuários conectados, como o cache evita downloads repetidos e os cuidados de segurança com cada mecanismo.
order: 6
level: Intermediário
keywords:
  [
    cookie,
    sessão,
    session,
    estado,
    state,
    cache,
    cache-control,
    etag,
    max-age,
    304,
    not modified,
    set-cookie,
    httponly,
    secure,
    samesite,
  ]
protocols: [http, https]
labs: [http]
tools: [services]
refs: [rfc6265, rfc9111, rfc9110, mdn-http, cartilha-certbr]
---

## O problema: HTTP não lembra

O HTTP é **sem estado**: cada requisição é independente. Isso simplifica servidores e permite escalar, mas aplicações precisam lembrar coisas — quem fez login, o que está no carrinho, a preferência de idioma. Além disso, baixar os mesmos arquivos a cada visita desperdiça rede e tempo. Cookies e cache resolvem esses dois problemas.

## Cookies

Um **cookie** é um pequeno par nome-valor que o servidor pede ao cliente para guardar e reenviar.

```http
HTTP/1.1 200 OK
Set-Cookie: sessao=a3f9c1; Secure; HttpOnly; SameSite=Lax; Path=/
```

Nas requisições seguintes para o mesmo site:

```http
GET /carrinho HTTP/1.1
Host: loja.example.com
Cookie: sessao=a3f9c1
```

### Atributos importantes

| Atributo          | Efeito                                                          |
| ----------------- | --------------------------------------------------------------- |
| Expires / Max-Age | Até quando o cookie vale; sem eles, dura até fechar o navegador |
| Domain / Path     | Para quais hosts e caminhos o cookie é enviado                  |
| Secure            | Só é enviado por HTTPS                                          |
| HttpOnly          | Não pode ser lido por scripts da página                         |
| SameSite          | Limita o envio em requisições originadas de outros sites        |

## Sessões

Uma **sessão** é o estado guardado no servidor, ligado a um identificador aleatório que vai no cookie. O cookie em si não deve conter dados sensíveis: é só a "senha temporária" que aponta para a sessão.

Fluxo típico: o usuário faz login; o servidor cria a sessão, gera um identificador imprevisível e o envia em `Set-Cookie`; cada requisição seguinte traz o cookie; no logout, o servidor destrói a sessão.

## Cache HTTP

O **cache** guarda respostas para reutilizá-las. Existe no navegador, em proxies e em CDNs.

| Cabeçalho                  | Função                                                                    |
| -------------------------- | ------------------------------------------------------------------------- |
| Cache-Control: max-age=300 | A resposta pode ser reutilizada por 300 segundos sem consultar o servidor |
| Cache-Control: no-store    | Não guardar em cache (dados sensíveis)                                    |
| Cache-Control: private     | Só o navegador pode guardar; proxies compartilhados não                   |
| ETag                       | Identificador da versão do recurso                                        |
| Last-Modified              | Data da última modificação                                                |

### Validação condicional

Quando a cópia expira, o cliente pergunta se mudou:

```http
GET /logo.png HTTP/1.1
If-None-Match: "v7"
```

Se não mudou, o servidor responde **304 Not Modified**, sem corpo, e o cliente reutiliza a cópia. Economiza a transferência do corpo, mas ainda custa uma ida e volta.

## Exemplo numérico

Uma página carrega 40 recursos estáticos, totalizando 2 MB. Sem cache, cada visita baixa 2 MB. Com `max-age` de um dia, visitas no mesmo dia não baixam nada; após expirar, revalidações com 304 custam alguns kilobytes de cabeçalhos.

## Relação com cibersegurança

- **Roubo de sessão:** quem obtém o cookie de sessão se passa pelo usuário. Use `Secure`, `HttpOnly`, identificadores longos e aleatórios e expiração.
- **CSRF:** o navegador envia cookies automaticamente; `SameSite` e tokens anti-CSRF reduzem o risco.
- **Cache de dados sensíveis:** páginas com dados pessoais devem usar `no-store` ou `private`, para não ficarem em caches compartilhados.
- **Privacidade:** cookies de terceiros permitem rastrear usuários entre sites.

## Aplicação no NetAtlas

O teste HTTP de **Serviços e protocolos** mostra o status e os redirecionamentos da resposta. O próprio NetAtlas não guarda o token de acesso em cookies nem em armazenamento persistente do navegador.

## Perguntas de revisão

Q: O que significa a resposta 304 Not Modified?
A: Que a cópia em cache do cliente ainda é válida; o servidor não reenvia o corpo.

Q: Para que serve o atributo HttpOnly?
A: Impede que scripts da página leiam o cookie, reduzindo o impacto de ataques de injeção de script.

Q: Por que o cookie de sessão deve ser aleatório e longo?
A: Para que não possa ser adivinhado; quem o possui age como o usuário.
