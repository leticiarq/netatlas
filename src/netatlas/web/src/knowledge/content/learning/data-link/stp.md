---
title: Spanning Tree — evitando laços na camada de enlace
summary: Por que enlaces redundantes entre switches criam tempestades de broadcast, como o STP elege uma raiz e bloqueia portas, e as versões rápidas RSTP e MSTP.
order: 7
level: Avançado
keywords:
  [
    stp,
    spanning tree,
    árvore geradora,
    rstp,
    mstp,
    laço,
    loop,
    tempestade de broadcast,
    broadcast storm,
    bridge id,
    ponte raiz,
    root bridge,
    bpdu,
    porta raiz,
    porta designada,
    porta bloqueada,
    redundância,
  ]
protocols: [ethernet]
labs: [vlan]
tools: [monitoring]
refs: [ieee-8021q, kurose, netacad-essentials]
---

## O problema

Para tolerar falhas, redes ligam switches por mais de um caminho. Mas a camada de enlace Ethernet **não tem TTL**: um quadro de broadcast inundado num laço circula para sempre, multiplicando-se a cada switch. Em segundos surge uma **tempestade de broadcast**, que satura enlaces e processadores. Além disso, as tabelas MAC ficam instáveis, pois o mesmo MAC aparece alternadamente em portas diferentes.

## A solução

O **Spanning Tree Protocol (STP)** faz os switches calcularem, em conjunto, uma **árvore geradora** da topologia: um subconjunto de enlaces que liga todos os switches sem laços. As portas fora da árvore ficam **bloqueadas** — não encaminham dados, mas continuam escutando. Se um enlace ativo falhar, o protocolo recalcula e ativa um caminho alternativo.

Originalmente definido no IEEE 802.1D, o spanning tree hoje é especificado no IEEE 802.1Q, junto com suas versões rápida (RSTP) e múltipla (MSTP).

## Como a árvore é construída

Os switches trocam mensagens chamadas **BPDUs**.

1. **Eleição da raiz:** cada switch tem um **Bridge ID** (prioridade configurável + MAC). O de menor ID vira a **ponte raiz**.
2. **Porta raiz:** cada switch não raiz escolhe a porta com menor custo de caminho até a raiz.
3. **Porta designada:** em cada segmento, a porta que oferece o menor custo até a raiz encaminha para aquele segmento.
4. **Bloqueio:** portas que não são raiz nem designadas ficam bloqueadas.

O custo de cada enlace depende da velocidade: enlaces mais rápidos custam menos.

## Exemplo

Três switches em triângulo: S1 (prioridade menor, vira raiz), S2 e S3. Todos os enlaces com o mesmo custo.

| Switch | Porta raiz                     | Porta bloqueada                             |
| ------ | ------------------------------ | ------------------------------------------- |
| S1     | — (é a raiz; todas designadas) | —                                           |
| S2     | a que liga a S1                | —                                           |
| S3     | a que liga a S1                | a que liga a S2 (perde o desempate para S2) |

Resultado: S1–S2 e S1–S3 ativos; S2–S3 bloqueado. Se S1–S3 cair, S3 passa a usar o caminho por S2.

## Versões

| Versão       | Característica                                                                                                                |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| STP clássico | Convergência lenta (dezenas de segundos), com estados de escuta e aprendizado                                                 |
| RSTP         | Convergência em segundos ou menos, com negociação rápida entre vizinhos                                                       |
| MSTP         | Várias instâncias de árvore, cada uma associada a um grupo de VLANs, permitindo usar enlaces diferentes para VLANs diferentes |

## Boas práticas

- Defina a raiz deliberadamente (prioridade baixa no switch central), em vez de deixar o menor MAC decidir.
- Em portas de usuário, ative o modo de borda (a porta passa a encaminhar imediatamente) e a proteção que desativa a porta se ela receber BPDUs.
- Não desative o STP "porque a rede não tem laços": um cabo ligado por engano cria um.

## Relação com cibersegurança

Um dispositivo que envia BPDUs com prioridade baixíssima pode se tornar raiz e atrair tráfego, ou provocar recálculos frequentes que interrompem a rede. Proteções de BPDU e de raiz em portas de acesso evitam isso. Tempestades de broadcast também causam indisponibilidade — um problema de segurança no sentido da disponibilidade.

## Aplicação no NetAtlas

Uma tempestade de broadcast aparece como saturação súbita das interfaces. **Monitoramento** registra as taxas de recepção e transmissão e a utilização das interfaces locais configuradas, o que ajuda a perceber picos anormais de tráfego.

## Perguntas de revisão

Q: Por que laços são tão graves na camada de enlace?
A: Porque o quadro Ethernet não tem TTL; broadcasts circulam e se multiplicam indefinidamente.

Q: Como é escolhida a ponte raiz?
A: É o switch com o menor Bridge ID, formado pela prioridade e pelo endereço MAC.

Q: Uma porta bloqueada pelo STP fica desligada?
A: Não. Ela não encaminha dados, mas continua recebendo BPDUs e pode ser ativada se a topologia mudar.
