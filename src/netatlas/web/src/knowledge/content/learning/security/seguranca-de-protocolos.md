---
title: Segurança de protocolos — ARP, DHCP, DNS, e-mail, gerência e legados
summary: Por que muitos protocolos clássicos confiam cegamente nas mensagens recebidas, que riscos isso cria e quais versões seguras ou controles complementares usar em cada caso.
order: 9
level: Avançado
keywords:
  [
    segurança de protocolos,
    protocol security,
    arp,
    dhcp snooping,
    dns,
    dnssec,
    dot,
    doh,
    smtp,
    starttls,
    spf,
    dkim,
    dmarc,
    snmpv3,
    telnet,
    ftp,
    http,
    texto claro,
    cleartext,
    protocolos legados,
    ra guard,
  ]
protocols: [arp, ndp, dhcp, dns, smtp, snmp, ftp, http, ssh, tls]
labs: [arp, dhcp, dns]
tools: [services, security]
refs:
  [
    rfc4033,
    rfc7858,
    rfc8484,
    rfc8314,
    rfc3414,
    rfc6105,
    rfc4217,
    cartilha-certbr,
  ]
---

## O padrão comum

Muitos protocolos foram criados para redes pequenas e de confiança. Eles costumam:

- aceitar mensagens de qualquer remetente, sem autenticação;
- transmitir dados e credenciais em texto claro;
- não verificar a integridade das respostas.

Corrigir isso exigiu versões seguras dos protocolos ou controles na infraestrutura.

## Panorama

| Protocolo   | Risco principal                                 | Versão segura ou controle                                     |
| ----------- | ----------------------------------------------- | ------------------------------------------------------------- |
| ARP         | Respostas falsas desviam tráfego (spoofing)     | Inspeção dinâmica de ARP, segmentação, criptografia fim a fim |
| NDP (IPv6)  | Anúncios de roteador falsos                     | RA Guard (RFC 6105), SEND                                     |
| DHCP        | Servidor falso entrega gateway ou DNS malicioso | DHCP snooping                                                 |
| DNS         | Respostas forjadas, consultas expostas          | DNSSEC (autenticidade), DoT e DoH (privacidade)               |
| SMTP        | Remetente falso, mensagens em claro             | SPF, DKIM, DMARC; TLS na submissão e entre servidores         |
| POP3 / IMAP | Senhas em claro                                 | TLS implícito (995 / 993)                                     |
| HTTP        | Tudo em claro                                   | HTTPS com HSTS                                                |
| FTP         | Senha e arquivos em claro                       | SFTP ou FTPS                                                  |
| Telnet      | Sessão inteira em claro                         | SSH                                                           |
| SNMP v1/v2c | Community em claro                              | SNMPv3 com autenticação e cifragem                            |
| NTP         | Respostas falsas alteram relógios               | Autenticação de NTP, várias fontes                            |

## DNS em detalhe

O DNS tem dois problemas distintos, com soluções distintas:

| Problema                    | Solução                        | O que faz                                                   | O que não faz                                       |
| --------------------------- | ------------------------------ | ----------------------------------------------------------- | --------------------------------------------------- |
| Autenticidade das respostas | DNSSEC (RFC 4033)              | Assina registros; o resolvedor verifica a cadeia até a raiz | Não cifra; as consultas continuam visíveis          |
| Privacidade das consultas   | DoT (RFC 7858), DoH (RFC 8484) | Cifra o canal entre cliente e resolvedor                    | Não prova que o resolvedor recebeu dados autênticos |

## E-mail em detalhe

O SMTP entre servidores aceita TLS oportunista (STARTTLS): se ambos suportam, cifram; se não, seguem em claro — e um atacante no caminho pode remover o anúncio de STARTTLS. Para submissão e acesso, a RFC 8314 recomenda TLS implícito. A autenticidade do remetente depende de SPF, DKIM e DMARC publicados no DNS.

## STARTTLS versus TLS implícito

|             | STARTTLS                                            | TLS implícito                  |
| ----------- | --------------------------------------------------- | ------------------------------ |
| Como começa | Em claro; o cliente pede para ativar TLS            | Já começa com TLS              |
| Porta       | A mesma do protocolo em claro (ex.: 587, 143)       | Porta dedicada (ex.: 465, 993) |
| Risco       | Rebaixamento se o cliente aceitar continuar sem TLS | Menor                          |

## Protocolos legados no inventário

Encontrar Telnet, FTP sem TLS ou SNMP v1 numa rede é um achado relevante de auditoria. Mas o achado é **a presença do serviço**; sua gravidade depende de onde ele está acessível, que dados trafegam e que alternativas existem. Isolar equipamentos legados numa rede de gerência separada é uma mitigação comum quando a substituição não é possível.

::: lab dhcp

## Aplicação no NetAtlas

**Serviços e protocolos** ajuda a verificar o lado seguro: se o TLS de um serviço autorizado está correto e se registros DNS (como MX e TXT de políticas de e-mail) estão publicados. A verificação de porta TCP mostra se portas de protocolos legados (como 21 ou 23) aceitam conexão — exposição a investigar, não vulnerabilidade comprovada.

## Perguntas de revisão

Q: DNSSEC cifra as consultas DNS?
A: Não. Ele garante a autenticidade das respostas; a privacidade vem de DoT ou DoH.

Q: Que controle de switch impede servidores DHCP falsos?
A: O DHCP snooping, que só aceita ofertas vindas de portas confiáveis.

Q: Qual o risco do STARTTLS em relação ao TLS implícito?
A: Um atacante pode tentar suprimir o anúncio de STARTTLS para forçar a comunicação em claro, se o cliente aceitar.
