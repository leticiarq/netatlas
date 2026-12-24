---
title: Proxies e CDN
summary: Intermediários entre cliente e servidor — proxy de encaminhamento, proxy reverso e redes de distribuição de conteúdo — e como eles afetam desempenho, segurança e diagnóstico.
order: 7
level: Intermediário
keywords:
  [
    proxy,
    forward proxy,
    proxy reverso,
    reverse proxy,
    cdn,
    content delivery network,
    cache,
    borda,
    edge,
    anycast,
    intermediário,
    502,
    504,
  ]
protocols: [http, https, dns, tls]
labs: [http]
tools: [services, routes]
refs: [kurose, rfc9110, rfc9111, mdn-http]
---

## Definição

Um **proxy** é um intermediário que recebe requisições de clientes e as repassa a servidores, podendo inspecionar, filtrar, guardar em cache ou modificar o tráfego.

- **Proxy de encaminhamento (forward proxy):** fica do lado dos clientes, que o usam para sair para a Internet. Exemplo: proxy corporativo que filtra sites.
- **Proxy reverso (reverse proxy):** fica do lado dos servidores e recebe as conexões em nome deles. Exemplo: o servidor que termina o TLS e distribui requisições entre várias instâncias de uma aplicação.

Uma **CDN** (Content Delivery Network) é uma rede de proxies reversos com cache espalhados pelo mundo, perto dos usuários.

## Que problemas resolvem

| Problema                            | Solução com intermediário                                       |
| ----------------------------------- | --------------------------------------------------------------- |
| Mesmo conteúdo baixado muitas vezes | Cache no proxy ou na CDN                                        |
| Servidor longe dos usuários         | CDN entrega de um ponto próximo, reduzindo atraso de propagação |
| Muitos acessos simultâneos          | Distribuição de carga e absorção de picos                       |
| Controle de acesso e auditoria      | Proxy corporativo aplica políticas                              |
| Exposição direta dos servidores     | Proxy reverso esconde a origem e centraliza TLS                 |

## Como uma CDN direciona o usuário

Duas técnicas comuns:

1. **DNS:** o nome do site aponta (às vezes por CNAME) para um nome da CDN, cujo DNS responde com o endereço de um servidor próximo do resolvedor do usuário.
2. **Anycast:** o mesmo endereço IP é anunciado em vários locais; o roteamento leva cada usuário ao mais próximo.

Se o conteúdo está no cache do ponto de presença, a resposta sai dali. Senão, a CDN busca na **origem**, guarda e responde.

## Exemplo numérico

Usuário em São Paulo, servidor de origem em Frankfurt: RTT de cerca de 200 ms. Uma página que exige 4 idas e voltas (DNS, TCP, TLS, HTTP) gasta perto de 800 ms só esperando a propagação. Com um ponto da CDN na mesma cidade e RTT de 10 ms, essas idas e voltas caem para cerca de 40 ms.

## Efeito nos diagnósticos

Intermediários mudam o que você observa:

- O IP que responde é o do proxy ou da CDN, não o da origem.
- Erros **502 Bad Gateway** e **504 Gateway Timeout** indicam que o intermediário não conseguiu resposta válida da origem — o intermediário está no ar.
- O traceroute termina na borda da CDN.
- O certificado TLS apresentado pode ser o da CDN, emitido para o nome do site.

## Relação com cibersegurança

- Proxies reversos e CDNs absorvem ataques de negação de serviço volumétricos e podem aplicar filtros de aplicação (WAF).
- Um proxy que termina TLS vê o conteúdo em claro; deve ser tão protegido quanto o servidor.
- Proxies de inspeção corporativa exigem instalar um certificado de autoridade próprio nos clientes — por isso devem ser transparentes à política da organização.
- Cabeçalhos como `X-Forwarded-For` informam o IP do cliente original, mas podem ser forjados se o servidor confiar neles sem filtro.

## Aplicação no NetAtlas

O teste HTTP de **Serviços e protocolos** revela redirecionamentos e status; **Rotas** mostra se o caminho termina cedo, numa borda de CDN. Ver também [Balanceamento e proxy reverso](#learning/modern-networks/balanceamento-e-proxy-reverso).

## Perguntas de revisão

Q: Qual a diferença entre proxy de encaminhamento e proxy reverso?
A: O de encaminhamento atua em nome dos clientes; o reverso atua em nome dos servidores.

Q: Um erro 504 significa que o site inteiro está fora do ar?
A: Não necessariamente; significa que o intermediário não recebeu resposta da origem a tempo.

Q: Por que a CDN reduz o tempo de carregamento?
A: Porque responde de um ponto próximo, com RTT menor, e de cache, sem precisar consultar a origem.
