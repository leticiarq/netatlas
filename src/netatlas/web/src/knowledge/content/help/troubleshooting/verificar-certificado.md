---
title: Verificar o certificado de um site
summary: Como conferir validade, cadeia, identidade e versão TLS de um servidor autorizado e entender as falhas comuns.
order: 110
keywords:
  [
    certificado,
    https,
    tls,
    expirado,
    inválido,
    cadeia,
    cadeado,
    aviso de segurança,
  ]
articles: [security/certificados-e-pki, security/tls, application/https]
labs: [tls, real-tls]
tools: [security, services, monitoring]
---

## Situação

O navegador mostra aviso de certificado, ou você quer saber quando um certificado expira.

## Passo a passo no NetAtlas

1. Em [Segurança](#security), informe o IP autorizado e a porta (443 por padrão) e clique em **Verificar TLS**.
2. Leia a validade, a versão negociada e os dias até a expiração.
3. Para acompanhar, cadastre o serviço com protocolo TLS em [Monitoramento](#monitoring) e defina o alerta de expiração TLS.

## Como interpretar

| Resultado                    | Causa provável                                                  |
| ---------------------------- | --------------------------------------------------------------- |
| Expirado ou ainda não válido | Certificado vencido ou relógio errado em uma das pontas         |
| Cadeia não verificada        | Falta certificado intermediário ou a autoridade não é confiável |
| Nome ou IP divergente        | O certificado foi emitido para outro nome                       |
| Versão TLS antiga            | Servidor ainda aceita TLS 1.0 ou 1.1                            |

O NetAtlas valida a identidade contra o IP informado. Como a maioria dos certificados é emitida para nomes DNS, a falha de identidade nesse caso é esperada e não indica problema no site.
