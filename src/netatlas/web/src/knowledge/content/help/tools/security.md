---
title: Segurança
summary: Verificação de certificados TLS sob demanda e auditoria das hipóteses e limitações do motor e das verificações cadastradas.
order: 19
tool: security
keywords:
  [
    segurança,
    tls,
    certificado,
    validade,
    cadeia,
    auditoria,
    expiração,
    hipóteses,
  ]
articles:
  [security/certificados-e-pki, security/tls, security/fundamentos-de-seguranca]
labs: [tls, real-tls]
tools: [alerts, services]
---

## Para que serve

Valida o certificado TLS apresentado por um servidor autorizado e mostra as hipóteses que o motor usa nas análises, para que os resultados sejam lidos com o devido cuidado.

## Passo a passo

1. Em **Verificar certificado TLS**, informe o **IP autorizado para TLS**, a **Porta TLS autorizada** (443 por padrão) e o timeout.
2. Marque a confirmação de autorização e clique em **Verificar TLS**.
3. Leia a tabela do certificado e a **Evidência do motor**.
4. Em **Hipóteses e limitações do motor**, clique em **Atualizar auditoria** para ver as condições das verificações cadastradas.

## Como interpretar

A verificação confere cadeia, datas e identidade em relação ao IP informado. Muitos certificados são emitidos apenas para nomes DNS: nesse caso, a falha de identidade para um IP é o comportamento correto, não um defeito do servidor.

## Limitações

Esta página não é um IDS, um IPS nem uma análise completa de segurança. Um dispositivo novo ou uma mudança de associação IP/MAC não confirma ataque. Alertas ficam em [Alertas](#alerts).
