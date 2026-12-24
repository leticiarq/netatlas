---
title: Conectividade
summary: Todos os diagnósticos sob demanda — ping, traceroute, DNS, TCP, HTTP, HTTPS e TLS — em um único formulário.
order: 14
tool: diagnostics
keywords:
  [
    conectividade,
    diagnóstico,
    ping,
    traceroute,
    dns,
    tcp,
    http,
    https,
    tls,
    teste,
  ]
articles:
  [network/icmp, transport/conexao-tcp, application/dns, application/http]
labs: [real-icmp, real-tcp, real-dns]
tools: [latency, routes, services]
---

## Para que serve

Reúne todos os tipos de teste ativo. As páginas Latência e perda, Rotas e Serviços e protocolos oferecem os mesmos testes com o tipo já selecionado.

## Passo a passo

1. Escolha o **Tipo de diagnóstico**.
2. Informe o **IP de destino autorizado** — sempre um endereço literal; nomes de domínio não são aceitos como destino.
3. Para DNS, informe o **IP do servidor DNS autorizado**, o **Domínio da consulta DNS** e marque os **Tipos de registro** (A, AAAA, CNAME, MX, TXT).
4. Para TCP, HTTP, HTTPS, TLS e DNS, confira a **Porta autorizada**.
5. Ajuste o **Timeout (segundos)**.
6. Marque **Confirmo autorização para este destino, porta e tráfego.** e clique em **Executar diagnóstico**.

## Como interpretar

O painel de resultado mostra métricas, a interpretação determinística e links para estudar o assunto. Cada execução fica no **Histórico de diagnósticos** da página.

| Tipo         | O que confirma                                              |
| ------------ | ----------------------------------------------------------- |
| Ping         | Respostas ICMP Echo, RTT, jitter e perda                    |
| Traceroute   | Saltos que responderam com ICMP                             |
| DNS          | Respostas do servidor consultado para cada tipo de registro |
| TCP          | Se o handshake foi concluído, recusado ou não respondeu     |
| HTTP / HTTPS | Código de status de uma requisição GET                      |
| TLS          | Versão negociada, validade e cadeia do certificado          |

## Limitações

Ausência de resposta não prova que o destino está desligado, e uma porta aberta não indica vulnerabilidade. Destinos e portas fora do escopo são recusados pelo servidor.
