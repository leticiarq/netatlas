---
title: Topologias físicas e lógicas
summary: Estrela, barramento, anel, malha e árvore — como os nós se ligam fisicamente, como os dados circulam logicamente e o efeito disso em falhas e desempenho.
order: 6
level: Iniciante
keywords:
  [
    topologia,
    topology,
    estrela,
    star,
    barramento,
    bus,
    anel,
    ring,
    malha,
    mesh,
    árvore,
    tree,
    física,
    lógica,
  ]
protocols: [ethernet]
labs: [vlan]
tools: [devices]
refs: [kurose, netacad-essentials, ieee-8023, ieee-8021q]
---

## Definição

**Topologia** é a forma como os nós de uma rede se ligam. Há duas visões:

- **Topologia física:** o desenho dos cabos e enlaces reais.
- **Topologia lógica:** o caminho que os dados percorrem e quem compartilha o meio.

As duas podem ser diferentes. Uma rede com hub era fisicamente uma estrela, mas logicamente um barramento, porque todo sinal chegava a todos. Uma rede com switch é estrela nas duas visões.

## Representação

Selecione cada topologia no diagrama para ver o desenho e suas características.

::: diagram topology

## Comparação

| Topologia  | Como se liga                                      | Vantagens                                         | Desvantagens                                             | Onde aparece hoje                                                      |
| ---------- | ------------------------------------------------- | ------------------------------------------------- | -------------------------------------------------------- | ---------------------------------------------------------------------- |
| Estrela    | Cada nó a um equipamento central                  | Falha de um cabo afeta só um nó; fácil de ampliar | O centro é ponto único de falha                          | LANs Ethernet com switch, Wi-Fi                                        |
| Barramento | Todos num mesmo meio compartilhado                | Pouco cabo                                        | Uma falha no meio derruba todos; colisões                | Ethernet coaxial antiga; conceito ainda útil para meios compartilhados |
| Anel       | Cada nó ligado a dois vizinhos, formando um ciclo | Acesso ordenado ao meio                           | Uma quebra interrompe o anel, salvo se houver anel duplo | Redes metropolitanas em fibra com anel duplo                           |
| Malha      | Vários caminhos entre os nós                      | Redundância e tolerância a falhas                 | Custo e complexidade                                     | Núcleo da Internet, data centers, Wi-Fi mesh                           |
| Árvore     | Estrelas ligadas hierarquicamente                 | Organiza grandes redes por andares e prédios      | Falha num nível alto isola um ramo                       | Redes de campus (acesso, distribuição, núcleo)                         |

## Malha completa e parcial

Numa **malha completa**, todo nó tem enlace com todos os outros: são N × (N − 1) / 2 enlaces. Com 10 nós, 45 enlaces; com 100 nós, 4950. Por isso a malha completa só se usa entre poucos nós críticos. A **malha parcial**, com alguns caminhos alternativos, é o equilíbrio usado no núcleo das redes.

## Topologia e protocolos de enlace

Caminhos redundantes entre switches criam laços. Sem proteção, um quadro de broadcast circularia para sempre. Protocolos como o **Spanning Tree** bloqueiam enlaces redundantes até que sejam necessários; ver [Spanning Tree](#learning/data-link/stp). Roteadores lidam com laços de outra forma: o campo TTL descarta pacotes que circulam demais.

## Exemplo cotidiano

Um escritório tem um switch em cada andar (estrelas) ligados a um switch central no térreo. Fisicamente é uma árvore. Se o enlace entre o 3º andar e o térreo cair, o 3º andar continua se comunicando internamente, mas fica isolado do restante — exceto se houver um segundo enlace, o que transforma a árvore numa malha parcial.

## Relação com cibersegurança e disponibilidade

- Pontos únicos de falha são também pontos únicos de ataque: um switch central comprometido expõe todo o tráfego.
- Redundância aumenta disponibilidade, mas cada caminho extra precisa da mesma política de segurança.
- Conhecer a topologia ajuda a posicionar firewalls e sensores de monitoramento.

## Aplicação no NetAtlas

O NetAtlas não desenha a topologia física automaticamente; a ferramenta **Dispositivos** lista os vizinhos que o servidor observou (inventário passivo, sem varredura), ponto de partida para documentar a topologia manualmente.

## Perguntas de revisão

Q: Por que uma rede com hub era fisicamente estrela e logicamente barramento?
A: Os cabos convergiam para o hub, mas ele repetia cada sinal para todas as portas, então todos compartilhavam o mesmo meio.

Q: Quantos enlaces tem uma malha completa de 6 nós?
A: 6 × 5 / 2 = 15 enlaces.

Q: Que mecanismo evita laços infinitos em topologias redundantes de switches?
A: O Spanning Tree Protocol, que bloqueia portas redundantes.
