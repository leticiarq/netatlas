---
title: TLS — Transport Layer Security
summary: Como o TLS protege conexões — handshake do TLS 1.3, suítes de cifra, SNI, retomada de sessão, versões obsoletas e como interpretar o resultado de uma verificação TLS.
order: 4
level: Avançado
keywords:
  [
    tls,
    ssl,
    tls 1.3,
    tls 1.2,
    handshake,
    clienthello,
    serverhello,
    suíte de cifra,
    cipher suite,
    sni,
    alpn,
    ecdhe,
    aead,
    retomada,
    resumption,
    0-rtt,
    certificado,
    downgrade,
  ]
protocols: [tls, https, tcp, quic]
labs: [tls, real-tls]
tools: [security, services]
refs: [rfc9846, rfc8446, rfc8996, rfc9001, rfc5280, kurose]
---

## Definição

O **TLS** (Transport Layer Security) cria um canal seguro entre duas aplicações sobre um transporte confiável (normalmente TCP). Ele oferece **autenticação do servidor** (e, opcionalmente, do cliente), **confidencialidade** e **integridade**. É o sucessor do antigo SSL; o nome "SSL" ainda é usado informalmente.

A versão atual é o **TLS 1.3**, publicado originalmente como RFC 8446 e hoje especificado pela RFC 9846, que a substituiu. O TLS 1.2 continua em uso; TLS 1.0 e 1.1 foram descontinuados (RFC 8996).

## Onde ele fica

O TLS fica entre o transporte e a aplicação: a aplicação escreve dados em claro, o TLS os cifra e entrega ao TCP. Protocolos protegidos por TLS:

| Protocolo        | Com TLS                   | Porta convencional |
| ---------------- | ------------------------- | ------------------ |
| HTTP             | HTTPS                     | 443                |
| SMTP (submissão) | STARTTLS ou TLS implícito | 587 / 465          |
| IMAP / POP3      | IMAPS / POP3S             | 993 / 995          |
| DNS              | DNS sobre TLS             | 853                |
| FTP              | FTPS                      | 21 / 990           |

No **QUIC**, o handshake do TLS 1.3 é integrado ao transporte, sobre UDP.

## O handshake do TLS 1.3

::: diagram sequence tls

1. **ClientHello:** versões e suítes de cifra suportadas, um valor aleatório, a parte pública da troca de chaves (ECDHE) e extensões como **SNI** (o nome do servidor desejado) e **ALPN** (o protocolo de aplicação, como HTTP/2).
2. **ServerHello:** o servidor escolhe a suíte e envia sua parte da troca de chaves. A partir daqui, ambos derivam chaves e **o restante do handshake já vai cifrado**.
3. **Certificado e CertificateVerify:** o servidor envia sua cadeia de certificados e uma assinatura sobre o handshake, provando possuir a chave privada.
4. **Finished:** ambos confirmam, com um MAC sobre todo o handshake, que ninguém alterou as mensagens (proteção contra rebaixamento de versão).
5. Dados da aplicação fluem cifrados.

O TLS 1.3 completa o handshake em **1 RTT**, contra 2 RTT do TLS 1.2. Na retomada de uma sessão anterior, pode enviar dados já no primeiro voo (0-RTT), com o risco de repetição discutido em [QUIC](#learning/transport/quic).

::: lab tls

## Suítes de cifra

No TLS 1.3, a suíte define apenas a cifragem autenticada e o hash, por exemplo `TLS_AES_128_GCM_SHA256`. A troca de chaves é sempre Diffie-Hellman efêmero (sigilo futuro garantido), e algoritmos fracos do passado (RC4, cifras em modo CBC, troca de chaves RSA estática) foram removidos.

## Interpretando uma verificação TLS

| Resultado                 | Significado                                                                                                   |
| ------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Verificado                | Handshake concluído, cadeia confiável, nome confere                                                           |
| Certificado inválido      | Handshake ocorreu, mas a verificação falhou: expirado, nome divergente, emissor não confiável                 |
| Erro de handshake         | Não houve acordo: versão ou suíte incompatível, servidor que não fala TLS naquela porta, conexão interrompida |
| Tempo esgotado / recusado | Falha antes do TLS: problema de conectividade ou porta                                                        |

Dias para expirar baixos (por exemplo, menos de 15) indicam renovação urgente.

## Limites

- O TLS protege o conteúdo **em trânsito**; não protege dados nos sistemas finais.
- Metadados continuam visíveis: IPs, portas, volumes, tempos e, em geral, o nome no SNI.
- A autenticação depende da verificação correta do certificado pelo cliente.

## Relação com cibersegurança

- **Interceptação (man-in-the-middle):** só é possível se o cliente aceitar um certificado inválido ou confiar numa CA controlada pelo atacante.
- **Rebaixamento:** forçar versões antigas; o TLS 1.3 detecta tentativas e servidores devem desativar versões obsoletas.
- **Inspeção corporativa:** proxies que terminam o TLS exigem instalar uma CA própria nos clientes — decisão que deve ser transparente e controlada.

## Aplicação no NetAtlas

**Segurança** e **Serviços e protocolos** executam um handshake TLS real com um serviço autorizado e mostram estado, versão negociada, verificação de nome e cadeia, datas e dias até a expiração.

::: experiment tls

## Perguntas de revisão

Q: Quantos RTTs o handshake completo do TLS 1.3 leva?
A: Um RTT.

Q: Para que serve a extensão SNI?
A: Para o cliente informar o nome do servidor desejado, permitindo que vários sites compartilhem o mesmo IP com certificados diferentes.

Q: "Erro de handshake" e "certificado inválido" são a mesma coisa?
A: Não. No erro de handshake não houve acordo de parâmetros; no certificado inválido o handshake ocorreu, mas a verificação do certificado falhou.
