---
title: Um site não funciona
summary: Verificação em camadas — DNS, conectividade, porta TCP, TLS e HTTP — para descobrir em que etapa o acesso falha.
order: 102
keywords:
  [
    site não abre,
    página não carrega,
    erro de site,
    http,
    https,
    dns,
    certificado,
    404,
    500,
  ]
articles:
  [application/http, application/https, application/dns, transport/conexao-tcp]
labs: [http, dns, tls, real-http, real-dns]
tools: [services, diagnostics, security]
---

## Sintoma

Um site específico não abre, abre com erro ou mostra aviso de certificado, enquanto outros funcionam.

## Hipóteses

O acesso a um site passa por etapas: resolver o nome (DNS), alcançar o IP, abrir a conexão TCP, negociar TLS (no HTTPS) e receber uma resposta HTTP. A falha está em uma delas.

## Passo a passo no NetAtlas

1. **DNS**: em [Serviços e protocolos](#services), consulte o domínio no IP do servidor DNS autorizado, marcando A e AAAA. Anote o IP retornado.
2. **Conectividade**: se o IP estiver no escopo autorizado, faça um ping em [Latência e perda](#latency). Sem resposta, continue: o ICMP pode estar filtrado.
3. **TCP**: teste a porta 443 (ou 80) do IP com o tipo TCP.
4. **TLS**: em [Segurança](#security), verifique o certificado. Lembre que certificados emitidos apenas para nomes falham quando validados para um IP.
5. **HTTP**: com o tipo HTTP ou HTTPS, veja o código de status.

## Como interpretar

| Etapa que falha  | Leitura provável                                                                                       |
| ---------------- | ------------------------------------------------------------------------------------------------------ |
| DNS com NXDOMAIN | O nome não existe ou foi digitado errado                                                               |
| DNS sem resposta | Resolvedor inacessível; veja [IP funciona, domínio não](#help/troubleshooting/ip-funciona-dominio-nao) |
| TCP sem resposta | Filtro no caminho ou servidor fora do ar                                                               |
| TCP recusado     | Host ativo sem serviço na porta                                                                        |
| TLS inválido     | Certificado expirado, cadeia incompleta ou nome divergente                                             |
| HTTP 4xx         | Problema na requisição: recurso inexistente, acesso negado                                             |
| HTTP 5xx         | Erro no servidor ou em algo atrás dele                                                                 |

## Limites da conclusão

Só é possível testar destinos autorizados. Sites de terceiros fora do escopo não podem ser sondados pelo NetAtlas.
