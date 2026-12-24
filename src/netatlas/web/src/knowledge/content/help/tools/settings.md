---
title: Configurações
summary: Escopo efetivo de redes e portas autorizadas, limites da API e do monitor e retenção, definidos pelo operador do servidor.
order: 22
tool: settings
keywords:
  [
    configurações,
    escopo,
    redes autorizadas,
    portas autorizadas,
    limites,
    retenção,
    variáveis,
  ]
articles: [security/hardening, security/firewalls-e-segmentacao]
labs: [firewall]
tools: [monitoring]
---

## Para que serve

Mostra, somente para leitura, o que o servidor permite: redes autorizadas para sondas ativas, portas autorizadas, limites da API, limites máximos do monitor e retenção.

## Passo a passo

1. Em **Redes e portas autorizadas**, confira se o destino que você quer testar está dentro de alguma rede listada.
2. Em **Limites efetivos da API**, veja timeouts e limites de requisições.
3. Em **Retenção e configuração do monitor**, confira por quanto tempo os dados são guardados.

## Como alterar

A interface não altera o escopo, de propósito. O operador ajusta as variáveis `NETATLAS_` no servidor e reinicia a API. Se nenhuma rede estiver autorizada, todas as sondas ativas serão recusadas.

## Por que o escopo existe

Limitar destinos, portas, frequência e timeouts evita que a ferramenta seja usada contra redes de terceiros e reduz o impacto de cada teste.
