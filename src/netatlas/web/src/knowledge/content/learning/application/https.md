---
title: HTTPS — HTTP protegido por TLS
summary: O que o HTTPS garante e o que não garante, como o certificado prova a identidade do servidor, HSTS e erros comuns de certificado.
order: 5
level: Intermediário
keywords:
  [
    https,
    http seguro,
    tls,
    ssl,
    certificado,
    certificate,
    cadeado,
    hsts,
    sni,
    porta 443,
    criptografia,
    autenticidade,
  ]
protocols: [https, http, tls, tcp, quic]
labs: [tls, real-tls]
tools: [services, security]
refs: [rfc9110, rfc9846, rfc5280, rfc6797, rfc8996, mdn-http, cartilha-certbr]
---

## Definição

**HTTPS** não é um protocolo diferente do HTTP: é **HTTP transportado dentro de uma sessão TLS**. As mensagens HTTP são exatamente as mesmas; o TLS as cifra e protege. No HTTP/1.1 e no HTTP/2, o TLS roda sobre TCP, por convenção na porta 443. No HTTP/3, o QUIC incorpora o TLS 1.3 e roda sobre UDP.

## O que o HTTPS garante

| Propriedade               | Significado                           | Mecanismo                                                                         |
| ------------------------- | ------------------------------------- | --------------------------------------------------------------------------------- |
| Confidencialidade         | Quem observa a rede não lê o conteúdo | Cifragem simétrica com chaves negociadas no handshake                             |
| Integridade               | Alterações no caminho são detectadas  | Cifragem autenticada (AEAD)                                                       |
| Autenticidade do servidor | O cliente fala com o dono do nome     | Certificado assinado por autoridade confiável e verificado contra o nome acessado |

## O que o HTTPS não garante

- **Que o site é honesto.** Um site fraudulento também pode ter certificado válido para o próprio nome. O cadeado prova que você está conectado ao dono do nome, não que o dono é confiável.
- **Sigilo de metadados.** Endereços IP, portas, horários e volumes continuam visíveis; o nome do servidor costuma aparecer no SNI do handshake.
- **Segurança da aplicação.** Falhas de programação no servidor continuam exploráveis por HTTPS.

## Como funciona, em alto nível

::: diagram sequence tls

1. O cliente abre a conexão de transporte e envia o ClientHello, com versões e algoritmos suportados e o nome do servidor (SNI).
2. O servidor responde com seus parâmetros e o **certificado**.
3. O cliente verifica a cadeia de certificados até uma autoridade confiável, a validade e se o nome acessado consta no certificado.
4. As partes derivam chaves de sessão; a partir daí, as mensagens HTTP trafegam cifradas.

Detalhes do handshake estão em [TLS](#learning/security/tls) e de certificados em [Certificados e PKI](#learning/security/certificados-e-pki).

## Erros de certificado comuns

| Erro                      | Causa provável                                                         |
| ------------------------- | ---------------------------------------------------------------------- |
| Certificado expirado      | A data atual está depois de "não válido após"                          |
| Nome não corresponde      | O nome acessado não está no certificado (por exemplo, acessar pelo IP) |
| Emissor desconhecido      | Certificado autoassinado ou cadeia incompleta no servidor              |
| Relógio errado no cliente | Um certificado válido parece expirado ou ainda não válido              |

Nunca ignore um alerta de certificado em sites que pedem dados sensíveis: é exatamente o sinal de uma possível interceptação.

::: lab tls

## Redirecionamento e HSTS

Muitos sites aceitam HTTP na porta 80 só para redirecionar (301) ao HTTPS. O primeiro acesso, porém, fica exposto. O cabeçalho **HSTS** (`Strict-Transport-Security`) instrui o navegador a usar sempre HTTPS naquele domínio pelo período indicado, eliminando essa janela nas visitas seguintes.

## Versões de TLS

TLS 1.0 e 1.1 foram descontinuados (RFC 8996). Servidores devem oferecer TLS 1.2 e 1.3; o TLS 1.3 é especificado atualmente pela RFC 9846.

## Aplicação no NetAtlas

**Serviços e protocolos** verifica o certificado TLS de um destino autorizado: se a cadeia é confiável, se o nome confere, a versão negociada e quantos dias faltam para expirar. **Segurança** reúne verificações de exposição de serviços.

::: experiment tls

## Erros comuns

- **"HTTPS é outro protocolo."** É HTTP sobre TLS.
- **"Site com cadeado é seguro."** O cadeado autentica o nome e cifra o tráfego; não avalia a honestidade do site.
- **"HTTPS sempre usa TCP."** Com HTTP/3, usa QUIC sobre UDP.

## Perguntas de revisão

Q: Quais três propriedades o HTTPS oferece?
A: Confidencialidade, integridade e autenticidade do servidor.

Q: Acessar um site pelo endereço IP costuma gerar que erro de certificado?
A: Nome não corresponde, porque o certificado foi emitido para o nome de domínio.

Q: Para que serve o HSTS?
A: Para que o navegador use sempre HTTPS em um domínio, sem passar antes pelo HTTP sem proteção.
