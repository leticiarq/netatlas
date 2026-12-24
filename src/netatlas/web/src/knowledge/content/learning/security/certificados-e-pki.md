---
title: Certificados digitais e PKI
summary: O que um certificado X.509 contém, cadeias de confiança, autoridades certificadoras, validação de nome e de datas, revogação e os erros de certificado mais comuns.
order: 3
level: Intermediário
keywords:
  [
    certificado,
    certificate,
    x.509,
    pki,
    infraestrutura de chaves públicas,
    autoridade certificadora,
    ca,
    certificate authority,
    cadeia,
    chain,
    raiz,
    root,
    intermediário,
    intermediate,
    san,
    subject alternative name,
    validade,
    expiração,
    revogação,
    ocsp,
    crl,
    autoassinado,
    self-signed,
  ]
protocols: [tls, https]
labs: [tls, real-tls]
tools: [security, services]
refs: [rfc5280, rfc9846, rfc6797, cartilha-certbr, kurose]
---

## O problema

A criptografia de chave pública resolve muitas coisas, mas cria uma pergunta: **como saber que esta chave pública pertence mesmo a `www.example.com`?** Um atacante no caminho poderia apresentar a própria chave. O **certificado digital** é a resposta: um documento assinado por uma terceira parte confiável, que liga uma chave pública a uma identidade.

## O que um certificado X.509 contém

| Campo                    | Exemplo                               | Função                                     |
| ------------------------ | ------------------------------------- | ------------------------------------------ |
| Sujeito                  | CN=www.example.com                    | Identidade (histórico; hoje vale o SAN)    |
| Nomes alternativos (SAN) | www.example.com, example.com          | Nomes para os quais o certificado é válido |
| Chave pública            | curva elíptica ou RSA                 | A chave que está sendo certificada         |
| Emissor                  | uma autoridade certificadora          | Quem assinou                               |
| Validade                 | não antes de / não depois de          | Período de uso                             |
| Número de série          | identificador único no emissor        | Usado na revogação                         |
| Usos permitidos          | autenticação de servidor              | Para que serve                             |
| Assinatura               | gerada com a chave privada do emissor | Prova que o emissor atestou o conteúdo     |

O formato é definido pela RFC 5280.

## Cadeia de confiança

1. Sistemas operacionais e navegadores trazem uma lista de **certificados raiz** de autoridades certificadoras (CAs) confiáveis.
2. As raízes raramente assinam certificados de servidores diretamente; assinam **certificados intermediários**.
3. Os intermediários assinam os **certificados dos servidores** (folha).

Ao conectar, o servidor envia seu certificado e os intermediários. O cliente verifica cada assinatura até chegar a uma raiz confiável que ele já possui.

```text
Raiz (no repositório do cliente)
  └── Intermediário (enviado pelo servidor)
        └── www.example.com (enviado pelo servidor)
```

## O que o cliente verifica

1. **Cadeia:** cada assinatura é válida e termina numa raiz confiável.
2. **Nome:** o nome acessado está no SAN do certificado (curingas como `*.example.com` cobrem só um nível).
3. **Datas:** a data atual está dentro do período de validade.
4. **Uso:** o certificado é apropriado para autenticação de servidor.
5. **Revogação**, quando o cliente consulta (CRL, OCSP).
6. **Posse da chave privada:** durante o handshake TLS, o servidor assina dados com a chave privada correspondente — sem isso, qualquer um poderia reapresentar um certificado público.

## Erros comuns

| Erro                 | Causa típica                                                                | O que fazer                                                                           |
| -------------------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Certificado expirado | Renovação esquecida                                                         | Renovar; automatizar renovações                                                       |
| Nome não corresponde | Acesso pelo IP ou por nome não incluído no SAN                              | Usar o nome correto ou emitir certificado com o nome                                  |
| Emissor desconhecido | Autoassinado, CA interna não instalada ou intermediário ausente no servidor | Configurar a cadeia completa; distribuir a CA interna apenas em ambientes controlados |
| Ainda não válido     | Relógio do cliente atrasado                                                 | Sincronizar com NTP                                                                   |
| Revogado             | Chave comprometida ou certificado emitido por engano                        | Substituir                                                                            |

## Validação e tipos de certificado

As CAs verificam que o solicitante controla o domínio (validação de domínio) e, em alguns tipos, também a organização. O cadeado indica apenas que a conexão é com o dono do nome — **não** que o site é idôneo.

## Revogação

Se uma chave privada vaza, o certificado precisa ser invalidado antes de expirar. Mecanismos: listas de revogação (CRL), consultas online (OCSP) e respostas anexadas pelo próprio servidor. Como a revogação nem sempre é verificada de forma confiável, a indústria tem adotado validades cada vez mais curtas, o que torna a renovação automática essencial.

## Relação com cibersegurança

- Aceitar certificados inválidos desfaz a proteção do TLS e permite interceptação.
- Instalar CAs desconhecidas no sistema dá a quem as controla o poder de interceptar qualquer conexão.
- Monitorar a expiração evita indisponibilidade — muitas quedas de serviço são certificados vencidos.

## Aplicação no NetAtlas

**Segurança** e **Serviços e protocolos** verificam o certificado de um serviço autorizado e mostram se a cadeia foi verificada, se o nome confere, as datas de validade e quantos dias faltam para expirar.

::: experiment tls

## Perguntas de revisão

Q: Por que o servidor envia certificados intermediários?
A: Porque o cliente normalmente só tem as raízes; precisa dos intermediários para construir a cadeia até uma raiz confiável.

Q: O certificado de `*.example.com` vale para `a.b.example.com`?
A: Não. O curinga cobre apenas um nível.

Q: Um certificado válido garante que o site é confiável?
A: Não. Garante que a conexão é com quem controla o nome, não que essa pessoa ou empresa seja honesta.
