---
acronym: DNS
name: Domain Name System
category: application
kind: Protocolo da camada de aplicação e banco de dados distribuído de nomes
layer: Aplicação (7)
purpose: Traduzir nomes de domínio em endereços IP e outras informações, como servidores de correio e políticas publicadas.
transport: UDP para a maioria das consultas; TCP para respostas grandes e transferências de zona; também sobre TLS (DoT) e HTTPS (DoH)
ports: 53 (UDP e TCP), por convenção; 853 para DNS sobre TLS
header: dns
sequence: dns
related: [udp, tcp, tls, https, smtp]
refs: [rfc1034, rfc1035, rfc4033, rfc7858, rfc8484]
labs: [dns, real-dns]
tools: [services, packets]
articles:
  [
    application/dns,
    application/correio-eletronico,
    security/seguranca-de-protocolos,
  ]
keywords:
  [
    dns,
    nome,
    domínio,
    resolução,
    resolver,
    autoritativo,
    recursivo,
    registro,
    a,
    aaaa,
    cname,
    mx,
    txt,
    ns,
    ttl,
    nxdomain,
    dnssec,
  ]
---

## Funcionamento

O cliente (stub resolver do sistema) envia a consulta a um resolvedor recursivo. Se a resposta não estiver em cache, o resolvedor consulta iterativamente a raiz, o servidor do domínio de topo e o servidor autoritativo do domínio, guarda a resposta pelo TTL e a devolve ao cliente. Consultas e respostas usam o mesmo formato: cabeçalho de 12 bytes e seções de pergunta, resposta, autoridade e adicional.

## Tipos de mensagens e registros

| Elemento           | Valores comuns                        |
| ------------------ | ------------------------------------- |
| Mensagem           | Consulta (QR=0) ou resposta (QR=1)    |
| Código de resposta | NOERROR, NXDOMAIN, SERVFAIL, REFUSED  |
| Registros          | A, AAAA, CNAME, MX, NS, TXT, PTR, SOA |

## Exemplo de comunicação

```text
cliente -> resolvedor   consulta  www.example.com  AAAA
resolvedor -> cliente   resposta  www.example.com  300  AAAA  2001:db8::80
```

Uma resposta NOERROR sem registros AAAA indica que o nome existe, mas não tem endereço IPv6.

## Características de segurança

O DNS tradicional não autentica respostas nem cifra consultas. Riscos: envenenamento de cache, sequestro de domínios, uso de resolvedores abertos para amplificação e exposição de hábitos de navegação. Controles: DNSSEC para autenticidade, DoT e DoH para privacidade, resolvedores restritos aos próprios clientes e monitoramento de consultas incomuns.
