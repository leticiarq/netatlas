---
title: Meios de transmissão — par trançado, coaxial, fibra óptica e sem fio
summary: Meios guiados e não guiados, categorias de par trançado, fibra monomodo e multimodo, coaxial, transmissão por rádio e critérios para escolher cada um.
order: 2
level: Iniciante
keywords:
  [
    meio de transmissão,
    transmission medium,
    par trançado,
    twisted pair,
    utp,
    stp,
    categoria,
    cat5e,
    cat6,
    cat6a,
    coaxial,
    fibra óptica,
    optical fiber,
    monomodo,
    multimodo,
    sem fio,
    wireless,
    rádio,
    micro-ondas,
    satélite,
    rj45,
  ]
protocols: [ethernet]
labs: [physical]
tools: [monitoring]
refs: [ieee-8023, ieee-80211, kurose, netacad-essentials]
---

## Meios guiados e não guiados

- **Guiados:** o sinal segue um condutor físico — cobre ou vidro.
- **Não guiados:** o sinal se propaga livremente pelo espaço — rádio, micro-ondas, infravermelho.

O custo do cabo costuma ser pequeno perto do custo de instalação (mão de obra, dutos); por isso redes novas instalam cabos com folga de capacidade.

## Par trançado

Pares de fios de cobre torcidos um sobre o outro. A torção faz com que interferências externas afetem os dois fios de modo igual; como o receptor mede a **diferença** entre eles, a interferência se cancela. Um cabo Ethernet típico tem quatro pares e conectores RJ45.

| Categoria | Uso típico em Ethernet                | Distância máxima típica             |
| --------- | ------------------------------------- | ----------------------------------- |
| Cat 5e    | 1 Gbit/s                              | 100 m                               |
| Cat 6     | 1 Gbit/s; 10 Gbit/s em trechos curtos | 100 m (10 Gbit/s até cerca de 55 m) |
| Cat 6A    | 10 Gbit/s                             | 100 m                               |

- **UTP:** sem blindagem, o mais comum.
- **STP / F/UTP:** com blindagem, para ambientes com muita interferência eletromagnética.

## Cabo coaxial

Um condutor central envolto por isolante, malha metálica e capa. A geometria concêntrica confina o campo e dá boa imunidade a interferência. Usado na Ethernet original (hoje obsoleta nesse papel), em TV a cabo e em redes de acesso de operadoras.

## Fibra óptica

Transmite pulsos de luz por um núcleo de vidro, aprisionados por reflexão interna total.

| Tipo      | Núcleo                     | Fonte de luz                | Alcance                                            | Uso                                                 |
| --------- | -------------------------- | --------------------------- | -------------------------------------------------- | --------------------------------------------------- |
| Multimodo | Mais largo (50 ou 62,5 µm) | LED ou laser de baixo custo | Centenas de metros                                 | Dentro de prédios e data centers                    |
| Monomodo  | Muito fino (cerca de 9 µm) | Laser                       | Dezenas a milhares de quilômetros com amplificação | Operadoras, enlaces entre prédios, cabos submarinos |

Vantagens: altíssima capacidade, baixa atenuação, imunidade a interferência eletromagnética, isolamento elétrico e dificuldade de grampeamento discreto. Desvantagens: conectores e emendas exigem cuidado e ferramentas especiais; a fibra não tolera curvas fechadas.

## Sem fio

O sinal é uma onda eletromagnética irradiada por antenas.

| Faixa / tecnologia        | Uso                  | Característica                                                                                               |
| ------------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------ |
| 2,4 GHz e 5 GHz, 6 GHz    | Wi-Fi                | Alcance de dezenas de metros; faixas não licenciadas                                                         |
| Faixas licenciadas        | Redes móveis 4G e 5G | Células de centenas de metros a quilômetros                                                                  |
| Micro-ondas ponto a ponto | Enlaces entre torres | Exige visada direta                                                                                          |
| Satélite                  | Regiões remotas      | Satélites geoestacionários têm RTT de cerca de meio segundo ou mais; constelações em órbita baixa, bem menos |

Problemas típicos do meio sem fio: atenuação com a distância e com obstáculos, **múltiplos percursos** (o sinal chega por reflexões com atrasos diferentes), interferência de outras redes e o fato de ser um **meio compartilhado** por natureza.

## Atraso de propagação por meio

A velocidade de propagação é próxima de 2 × 10⁸ m/s no cobre e na fibra, e próxima de 3 × 10⁸ m/s no ar. Um enlace de fibra de 1000 km tem cerca de 5 ms de atraso de propagação em cada sentido, independentemente da taxa de bits.

## Comparação

| Critério                  | Par trançado | Coaxial            | Fibra                   | Sem fio                     |
| ------------------------- | ------------ | ------------------ | ----------------------- | --------------------------- |
| Capacidade                | Alta         | Média a alta       | Altíssima               | Média a alta, compartilhada |
| Distância                 | 100 m        | Centenas de metros | Até milhares de km      | Dezenas de metros (Wi-Fi)   |
| Imunidade a interferência | Moderada     | Boa                | Total (eletromagnética) | Baixa                       |
| Mobilidade                | Não          | Não                | Não                     | Sim                         |
| Custo de instalação       | Baixo        | Médio              | Mais alto               | Baixo                       |

::: lab physical

## Relação com cibersegurança

Cabos em áreas públicas e tomadas de rede desocupadas permitem conexões não autorizadas: portas sem uso devem ser desativadas. O rádio ultrapassa paredes, então redes sem fio exigem autenticação e cifragem fortes.

## Aplicação no NetAtlas

**Monitoramento** registra o estado, a velocidade nominal e as taxas das interfaces locais configuradas; uma interface cabeada negociando abaixo do esperado (por exemplo, 100 Mbit/s num cabo que deveria dar 1 Gbit/s) indica cabo ou conector defeituoso.

## Perguntas de revisão

Q: Por que os fios do par trançado são torcidos?
A: Para que a interferência atinja os dois fios igualmente e seja cancelada na recepção diferencial.

Q: Que tipo de fibra é usado em enlaces de dezenas de quilômetros?
A: A monomodo.

Q: Aumentar a taxa de bits reduz o atraso de propagação?
A: Não. A propagação depende da distância e da velocidade do sinal no meio, não da taxa.
