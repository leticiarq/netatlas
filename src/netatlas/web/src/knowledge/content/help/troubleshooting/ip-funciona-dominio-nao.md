---
title: O IP funciona, mas o domínio não
summary: Quando o acesso por endereço funciona e por nome falha, o problema costuma estar na resolução DNS.
order: 104
keywords:
  [
    dns não funciona,
    domínio não resolve,
    nome não encontrado,
    nxdomain,
    servfail,
    resolvedor,
  ]
articles: [application/dns, application/dhcp, transport/udp]
labs: [dns, real-dns]
tools: [services, dashboard]
---

## Sintoma

O serviço responde quando acessado pelo IP, mas não pelo nome.

## Hipóteses

- O resolvedor configurado está inacessível ou não responde.
- O nome não existe (NXDOMAIN) ou não tem o tipo de registro pedido.
- A resposta está em cache com um valor antigo.
- Um filtro bloqueia UDP ou TCP na porta 53.

## Passo a passo no NetAtlas

1. Descubra o IP do resolvedor usado pela rede (normalmente entregue pelo DHCP).
2. Em [Serviços e protocolos](#services), escolha DNS, informe o IP do resolvedor, o domínio e os tipos A e AAAA.
3. Se não houver resposta, teste outro resolvedor autorizado. Se o outro responde, o problema está no primeiro.
4. Compare o IP retornado com o IP que funciona.

## Como interpretar

- **Sem resposta**: resolvedor parado, inacessível ou bloqueado.
- **NXDOMAIN**: o nome não existe; verifique a grafia.
- **NOERROR sem registros**: o nome existe, mas não tem o tipo consultado (por exemplo, sem AAAA).
- **IP diferente do esperado**: cache antigo ou registro alterado; o TTL indica quanto tempo a resposta pode ficar em cache.
