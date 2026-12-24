---
title: Detecção de erros — paridade, checksum e CRC
summary: Como receptores percebem bits corrompidos — paridade simples e bidimensional, checksum da Internet e CRC — com exemplos calculados e o que cada camada faz ao detectar um erro.
order: 5
level: Intermediário
keywords:
  [
    detecção de erros,
    error detection,
    paridade,
    parity,
    checksum,
    soma de verificação,
    crc,
    cyclic redundancy check,
    fcs,
    crc-32,
    correção de erros,
    fec,
    bit errado,
    ruído,
  ]
protocols: [ethernet, ipv4, tcp, udp]
labs: [physical]
tools: [latency, packets]
refs: [kurose, rfc1071, ieee-8023, bonaventure]
---

## O problema

Ruído, interferência e atenuação podem inverter bits durante a transmissão. O receptor precisa perceber isso para não entregar dados corrompidos. A técnica geral é o emissor acrescentar **bits redundantes**, calculados a partir dos dados; o receptor refaz o cálculo e compara.

Nenhum método detecta todos os erros possíveis, mas bons métodos tornam a chance de um erro passar despercebido extremamente pequena.

## Paridade

### Paridade simples

Acrescenta-se 1 bit para que o total de bits 1 seja par (paridade par).

```text
dados: 1011001  -> quatro 1s -> bit de paridade 0 -> 10110010
```

Detecta qualquer número **ímpar** de bits errados, mas não detecta dois erros no mesmo bloco.

### Paridade bidimensional

Os dados são organizados em linhas e colunas, com um bit de paridade para cada linha e cada coluna. Um único bit errado altera a paridade da sua linha e da sua coluna — o cruzamento indica qual bit inverter. Assim o método **detecta e corrige** um erro e detecta (sem corrigir) dois.

## Checksum da Internet

Usado nos cabeçalhos IPv4, UDP, TCP e ICMP (RFC 1071):

1. Divida os dados em palavras de 16 bits.
2. Some-as em complemento de um (o "vai um" que sai do bit mais alto volta a ser somado no bit mais baixo).
3. O checksum é o complemento (inversão de todos os bits) da soma.

O receptor soma tudo, inclusive o checksum; o resultado deve ser 16 bits em 1.

```text
palavra 1:     1100 1010 0011 0101
palavra 2:     0111 1011 0010 1100
soma:        1 0100 0101 0110 0001   (17 bits: sobrou um "vai um")
dobra:         0100 0101 0110 0010   (o bit excedente é somado de volta)
checksum:      1011 1010 1001 1101   (complemento)
```

É simples e rápido em software, mas fraco: não detecta, por exemplo, palavras trocadas de posição.

## CRC

O **CRC** (Cyclic Redundancy Check) trata os bits como coeficientes de um polinômio e usa divisão módulo 2 (sem "vai um", apenas XOR) por um **polinômio gerador** G de r + 1 bits:

1. Acrescente r zeros aos dados.
2. Divida por G em aritmética módulo 2; o resto, de r bits, é o CRC.
3. Transmita os dados seguidos do resto.
4. O receptor divide tudo por G: resto zero significa "sem erro detectado".

Exemplo pequeno: dados `110101`, G = `1011` (r = 3).

```text
110101000 ÷ 1011  (XOR sucessivos)
resto = 111
quadro transmitido: 110101 111
verificação no receptor: 110101111 ÷ 1011 deixa resto 000
```

Um CRC de r bits detecta todas as rajadas de erro com até r bits e a grande maioria das maiores. O **FCS** do Ethernet e do Wi-Fi é um **CRC-32**. CRCs são implementados em hardware na placa de rede.

## Comparação

| Método               | Bits extras      | Força                | Onde                                   |
| -------------------- | ---------------- | -------------------- | -------------------------------------- |
| Paridade simples     | 1                | Fraca                | Memórias, comunicações seriais simples |
| Paridade 2D          | linhas + colunas | Corrige 1 erro       | Exemplo didático de correção           |
| Checksum da Internet | 16               | Moderada             | IPv4, TCP, UDP, ICMP                   |
| CRC-32               | 32               | Forte contra rajadas | Ethernet, Wi-Fi, armazenamento         |

## O que acontece quando um erro é detectado

| Camada           | Ação                                                                    |
| ---------------- | ----------------------------------------------------------------------- |
| Enlace Ethernet  | Descarta o quadro silenciosamente e incrementa um contador de erros     |
| Enlace Wi-Fi     | Descarta; sem ACK, o emissor retransmite                                |
| IPv4 (cabeçalho) | Descarta o datagrama                                                    |
| TCP              | Descarta o segmento; a retransmissão vem do mecanismo de confiabilidade |
| UDP              | Descarta; a aplicação decide o que fazer                                |

Detectar erros **não é** corrigir. Em enlaces muito ruidosos ou de longa distância (satélite, redes móveis), usa-se também **correção antecipada de erros** (FEC), que envia redundância suficiente para reconstruir bits sem retransmitir.

## Relação com cibersegurança

Checksums e CRCs protegem contra erros **acidentais**, não contra alterações **intencionais**: um atacante pode alterar os dados e recalcular o CRC. Integridade contra adversários exige mecanismos criptográficos, como códigos de autenticação de mensagem (HMAC) ou cifragem autenticada. Ver [Criptografia](#learning/security/criptografia).

## Aplicação no NetAtlas

O NetAtlas não exibe contadores de erro de quadro; eles podem ser consultados no sistema operacional (por exemplo, `ip -s link` no Linux). Erros que crescem continuamente apontam para cabo, conector, interferência ou descasamento de duplex. **Latência e perda** mostra o efeito visível desses erros: pacotes perdidos.

## Perguntas de revisão

Q: A paridade simples detecta dois bits invertidos?
A: Não; a paridade volta a ficar correta e o erro passa despercebido.

Q: Por que o CRC é preferido no enlace?
A: Porque detecta rajadas de erro com eficiência e é fácil de calcular em hardware.

Q: Um CRC correto garante que ninguém alterou o quadro?
A: Não. Protege contra erros acidentais; um atacante pode recalculá-lo. Integridade contra ataques exige criptografia.
