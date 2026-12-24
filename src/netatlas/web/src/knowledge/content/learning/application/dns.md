---
title: DNS — o sistema de nomes de domínio
summary: Como nomes como www.example.com viram endereços IP — hierarquia, resolvedores, consultas recursivas e iterativas, tipos de registro, TTL e cache.
order: 2
level: Intermediário
keywords:
  [
    dns,
    domain name system,
    nome,
    domínio,
    resolução,
    resolver,
    resolvedor,
    recursivo,
    iterativo,
    autoritativo,
    raiz,
    tld,
    registro,
    record,
    a,
    aaaa,
    cname,
    mx,
    txt,
    ns,
    ttl,
    cache,
    nxdomain,
  ]
protocols: [dns, udp, tcp]
labs: [dns, real-dns]
tools: [services]
refs: [kurose, rfc1034, rfc1035, rfc4033, rfc7858, rfc8484, bonaventure]
---

## Definição

O **DNS** (Domain Name System) é um banco de dados **distribuído e hierárquico** que associa nomes de domínio a informações, principalmente endereços IP. É também o protocolo de aplicação usado para consultar esse banco.

Pessoas lembram nomes; roteadores trabalham com endereços. O DNS faz a ponte e, além disso, permite que um serviço mude de endereço sem que os usuários percebam.

## Por que distribuído

Um único servidor com todos os nomes do mundo seria ponto único de falha, ficaria longe da maioria dos usuários, receberia um volume impossível de consultas e exigiria manutenção centralizada. O DNS divide a responsabilidade:

| Nível                | Função                                              | Exemplo                                                 |
| -------------------- | --------------------------------------------------- | ------------------------------------------------------- |
| Raiz                 | Indica os servidores de cada domínio de topo        | 13 identidades de servidor raiz, replicadas por anycast |
| TLD (topo)           | Indica os servidores autoritativos de cada domínio  | `.com`, `.org`, `.br`                                   |
| Autoritativo         | Guarda os registros oficiais de um domínio          | servidores de `example.com`                             |
| Resolvedor recursivo | Busca a resposta para os clientes e guarda em cache | resolvedor do provedor ou da empresa                    |

## Como funciona uma resolução

O host pergunta ao seu **resolvedor recursivo**, que faz o trabalho pesado. Sem nada em cache, ele consulta a raiz, depois o TLD, depois o autoritativo — cada um responde com uma **referência** ao próximo, até chegar à resposta.

::: diagram sequence dns

- A consulta do host ao resolvedor é **recursiva**: "me traga a resposta final".
- As consultas do resolvedor aos servidores são **iterativas**: cada um responde "não sei, pergunte a este".

## Registros (resource records)

Cada registro tem nome, tipo, classe, TTL e valor.

| Tipo  | Significado                                                | Exemplo de valor                           |
| ----- | ---------------------------------------------------------- | ------------------------------------------ |
| A     | Endereço IPv4                                              | 192.0.2.10                                 |
| AAAA  | Endereço IPv6                                              | 2001:db8::10                               |
| CNAME | Apelido para outro nome                                    | www.example.com → example.com              |
| MX    | Servidor de correio do domínio, com preferência            | 10 mail.example.com                        |
| NS    | Servidor autoritativo da zona                              | ns1.example.com                            |
| TXT   | Texto livre, usado para verificações e políticas de e-mail | "v=spf1 -all"                              |
| PTR   | Nome associado a um endereço (resolução reversa)           | 10.2.0.192.in-addr.arpa → host.example.com |
| SOA   | Parâmetros da zona                                         | servidor primário, contato, temporizadores |

## TTL e cache

Todo registro tem um **TTL** (time to live) em segundos: por quanto tempo pode ser guardado em cache. Resolvedores e sistemas operacionais reutilizam respostas dentro do TTL, o que reduz atraso e carga.

Consequência prática: ao mudar o IP de um servidor, alguns usuários continuam indo ao endereço antigo até o TTL expirar. Reduzir o TTL alguns dias antes de uma migração é uma prática comum.

::: lab dns

## O protocolo

Consultas e respostas usam o mesmo formato de mensagem: um cabeçalho de 12 bytes e quatro seções (pergunta, resposta, autoridade e adicional). O transporte padrão é **UDP na porta 53**; respostas grandes ou transferências de zona usam **TCP na porta 53**. Há também variantes cifradas: DNS sobre TLS (porta 853) e DNS sobre HTTPS.

::: diagram header dns

## Respostas que não são endereços

| Resposta                       | Significado                                                       |
| ------------------------------ | ----------------------------------------------------------------- |
| NOERROR com registros          | O nome existe e há registros do tipo pedido                       |
| NOERROR sem registros (NODATA) | O nome existe, mas não tem registros daquele tipo                 |
| NXDOMAIN                       | O nome não existe                                                 |
| SERVFAIL                       | O resolvedor não conseguiu obter uma resposta válida              |
| REFUSED                        | O servidor recusou a consulta, por política                       |
| Tempo esgotado                 | Nenhuma resposta: pode ser perda, bloqueio ou servidor fora do ar |

Um domínio sem registro AAAA não está "quebrado": apenas não oferece IPv6.

## Relação com cibersegurança

- **Envenenamento de cache:** respostas forjadas aceitas pelo resolvedor desviam usuários. Defesas incluem portas de origem aleatórias, IDs aleatórios e **DNSSEC**, que assina os registros.
- **Privacidade:** consultas DNS tradicionais trafegam em texto claro; DoT e DoH as cifram.
- **Amplificação:** resolvedores abertos podem ser usados para refletir tráfego contra vítimas; resolvedores devem atender só a seus clientes.
- **Monitoramento:** consultas a domínios recém-criados ou incomuns ajudam a detectar malware.

## Aplicação no NetAtlas

A ferramenta **Serviços e protocolos** executa consultas DNS reais (A, AAAA, CNAME, MX e TXT) para domínios autorizados e mostra status, registros, TTL e tempo de resposta.

::: experiment dns

## Erros comuns

- **"O DNS está fora" quando o site não abre.** Se o nome resolve, o problema está em outra camada.
- **Confundir TTL do DNS com TTL do IP.** O primeiro é tempo de cache em segundos; o segundo é contador de saltos.
- **"CNAME no domínio raiz."** Um nome com CNAME não pode ter outros registros, por isso não se usa CNAME no ápice da zona.

## Perguntas de revisão

Q: Qual a diferença entre consulta recursiva e iterativa?
A: Na recursiva, o servidor consultado busca a resposta final; na iterativa, ele responde com uma referência ao próximo servidor a consultar.

Q: Qual registro indica o servidor de correio de um domínio?
A: O registro MX.

Q: Por que mudanças no DNS não são vistas por todos imediatamente?
A: Porque resolvedores guardam respostas em cache até o TTL expirar.
