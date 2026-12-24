---
title: Criptografia — simétrica, assimétrica, hashing e assinaturas
summary: Os blocos básicos da comunicação segura — cifras simétricas, criptografia de chave pública, troca de chaves, funções hash, MAC e assinaturas digitais — e como se combinam em protocolos reais.
order: 2
level: Intermediário
keywords:
  [
    criptografia,
    cryptography,
    cifra,
    cipher,
    simétrica,
    symmetric,
    aes,
    chacha20,
    assimétrica,
    asymmetric,
    chave pública,
    public key,
    rsa,
    curvas elípticas,
    diffie-hellman,
    ecdhe,
    hash,
    sha-256,
    mac,
    hmac,
    assinatura digital,
    digital signature,
    aead,
    sigilo futuro,
    forward secrecy,
  ]
protocols: [tls, ssh, https]
labs: [tls]
tools: [security]
refs: [kurose, rfc9846, rfc4251, cartilha-certbr]
---

## O que a criptografia oferece

| Objetivo          | Ferramenta                                                        |
| ----------------- | ----------------------------------------------------------------- |
| Confidencialidade | Cifragem (simétrica ou assimétrica)                               |
| Integridade       | Funções hash, MAC, cifragem autenticada                           |
| Autenticidade     | MAC (segredo compartilhado) ou assinatura digital (chave pública) |
| Acordo de chaves  | Diffie-Hellman                                                    |

Princípio de Kerckhoffs: a segurança deve depender apenas do **segredo da chave**, não do segredo do algoritmo. Algoritmos modernos são públicos e analisados por anos.

## Criptografia simétrica

A mesma chave cifra e decifra.

```text
texto cifrado = Cifra(chave, texto claro)
texto claro   = Decifra(chave, texto cifrado)
```

- Exemplos atuais: **AES** e **ChaCha20**.
- Muito rápida; usada para cifrar o volume de dados.
- Problema: as duas partes precisam ter a mesma chave secreta. Como combiná-la pela rede sem que ninguém a veja?

Com N participantes que precisam de chaves exclusivas por par, seriam N × (N − 1) / 2 chaves — inviável em larga escala.

## Criptografia assimétrica (de chave pública)

Cada participante tem um **par de chaves**: uma **pública**, que pode ser divulgada, e uma **privada**, que nunca sai do seu poder.

- O que é cifrado com a pública só é decifrado com a privada → confidencialidade.
- O que é assinado com a privada é verificado com a pública → autenticidade.

Exemplos: **RSA** e algoritmos de **curvas elípticas**. É muito mais lenta que a simétrica, por isso é usada para trocar chaves e assinar, não para cifrar grandes volumes.

## Troca de chaves Diffie-Hellman

Permite que duas partes **combinem um segredo** por um canal público, sem nunca transmiti-lo. Cada lado gera um valor secreto, envia um valor público derivado dele, e ambos calculam o mesmo segredo; um observador vê os valores públicos, mas não consegue calcular o segredo em tempo viável.

Usado com chaves efêmeras (ECDHE no TLS 1.3), oferece **sigilo futuro** (forward secrecy): mesmo que a chave privada do servidor vaze depois, as sessões gravadas no passado continuam protegidas.

Sozinho, Diffie-Hellman não autentica ninguém: um intermediário poderia fazer uma troca com cada lado. Por isso é combinado com **assinaturas** e certificados.

## Funções hash

Transformam dados de qualquer tamanho num resumo de tamanho fixo (por exemplo, 256 bits no SHA-256). Propriedades exigidas:

- **Resistência à pré-imagem:** dado o resumo, é inviável achar a entrada.
- **Resistência a colisões:** é inviável achar duas entradas com o mesmo resumo.
- **Efeito avalanche:** mudar um bit da entrada muda cerca de metade dos bits do resumo.

Usos: verificar integridade de arquivos baixados, compor assinaturas, armazenar senhas (com funções lentas e "sal" específicas para isso). MD5 e SHA-1 são considerados quebrados para resistência a colisões.

## MAC e assinaturas

|               | MAC (por exemplo, HMAC)                 | Assinatura digital                           |
| ------------- | --------------------------------------- | -------------------------------------------- |
| Chave         | Segredo compartilhado                   | Privada para assinar, pública para verificar |
| Quem verifica | Só quem tem o segredo                   | Qualquer um                                  |
| Não repúdio   | Não (os dois lados poderiam ter gerado) | Sim                                          |
| Velocidade    | Rápido                                  | Mais lento                                   |

Hoje, a cifragem dos dados costuma usar **AEAD** (cifragem autenticada, como AES-GCM e ChaCha20-Poly1305), que garante confidencialidade e integridade numa única operação.

## Como tudo se combina: o padrão híbrido

Protocolos como TLS e SSH seguem o mesmo roteiro:

1. **Autenticação** do servidor por assinatura, verificada com uma chave pública confiável (certificado ou chave de host conhecida).
2. **Acordo de chaves** com Diffie-Hellman efêmero.
3. **Derivação** de chaves simétricas de sessão a partir do segredo combinado.
4. **Cifragem autenticada** simétrica de todos os dados.

## Relação com cibersegurança

A criptografia falha mais por uso incorreto do que por quebra de algoritmos: chaves privadas mal guardadas, certificados não verificados, algoritmos obsoletos aceitos, números aleatórios previsíveis. Cifrar não resolve a segurança dos sistemas finais: um computador comprometido vê os dados antes da cifragem.

## Aplicação no NetAtlas

**Segurança** e **Serviços e protocolos** verificam o TLS de serviços autorizados: versão negociada, cadeia de certificados e validade. O laboratório de TLS simula o handshake e os erros de certificado.

## Perguntas de revisão

Q: Por que os protocolos usam criptografia assimétrica e simétrica juntas?
A: A assimétrica resolve autenticação e acordo de chaves; a simétrica, muito mais rápida, cifra os dados.

Q: O que é sigilo futuro?
A: A garantia de que sessões passadas permanecem protegidas mesmo se a chave privada de longo prazo vazar depois.

Q: Um hash serve para cifrar uma mensagem?
A: Não. Hash é de mão única; não permite recuperar a entrada. Serve para integridade e como bloco de assinaturas.
