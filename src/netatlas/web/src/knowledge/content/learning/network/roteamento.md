---
title: Roteamento — tabelas, maior prefixo e algoritmos
summary: Tabelas de roteamento, correspondência pelo maior prefixo, rotas estáticas e dinâmicas, e os algoritmos de estado de enlace (Dijkstra) e de vetor de distância (Bellman-Ford).
order: 10
level: Avançado
keywords:
  [
    roteamento,
    routing,
    tabela de rotas,
    routing table,
    maior prefixo,
    longest prefix match,
    rota estática,
    static route,
    rota dinâmica,
    dijkstra,
    bellman-ford,
    estado de enlace,
    link state,
    vetor de distância,
    distance vector,
    métrica,
    custo,
    convergência,
    contagem ao infinito,
  ]
protocols: [ipv4, ipv6, ospf, rip, bgp]
labs: [routing, real-traceroute]
tools: [routes]
refs: [kurose, rfc2328, rfc2453, rfc4632, bonaventure]
---

## Tabela de roteamento

Cada roteador (e cada host) mantém uma **tabela de roteamento**: para cada prefixo de destino, o próximo salto e a interface de saída.

| Destino          | Próximo salto | Interface | Origem                 |
| ---------------- | ------------- | --------- | ---------------------- |
| 192.0.2.0/24     | conectado     | eth0      | interface              |
| 198.51.100.0/24  | 192.0.2.254   | eth0      | estática               |
| 203.0.113.0/24   | 10.0.0.2      | eth1      | OSPF                   |
| 203.0.113.128/25 | 10.0.0.6      | eth2      | OSPF                   |
| 0.0.0.0/0        | 10.0.0.1      | eth1      | estática (rota padrão) |

## Correspondência pelo maior prefixo

Um destino pode casar com várias entradas. Vale a de **prefixo mais longo** (mais específica). Na tabela acima, um pacote para 203.0.113.200 casa com /0, /24 e /25; ganha o /25, e o pacote sai por eth2. Um pacote para 203.0.113.10 casa com /0 e /24; sai por eth1. A rota padrão /0 casa com tudo e só é usada quando não há nada mais específico.

## Rotas estáticas e dinâmicas

|                 | Estáticas                                   | Dinâmicas                       |
| --------------- | ------------------------------------------- | ------------------------------- |
| Configuração    | Manual                                      | Protocolos de roteamento        |
| Reação a falhas | Nenhuma, até alguém mudar                   | Automática                      |
| Custo           | Nenhum processamento extra                  | Troca de mensagens e cálculo    |
| Uso típico      | Redes pequenas, rota padrão, enlaces únicos | Redes com caminhos alternativos |

## O problema como grafo

Roteadores são **nós**; enlaces são **arestas** com um **custo** (que pode refletir atraso, capacidade ou política). Rotear é encontrar o caminho de menor custo total. Duas famílias de algoritmos resolvem isso.

## Estado de enlace e Dijkstra

Cada roteador conhece **toda a topologia**: inunda a rede com o estado dos seus enlaces e recebe o de todos os outros. Depois, calcula localmente os menores caminhos com o **algoritmo de Dijkstra**:

1. Comece com a origem a custo 0 e todos os outros a infinito.
2. Escolha o nó ainda não definitivo de menor custo e marque-o como definitivo.
3. Para cada vizinho dele, se passar por ele reduzir o custo, atualize o custo e o predecessor.
4. Repita até todos serem definitivos.

Exemplo do laboratório: de A para F, com A-B 2, A-C 5, B-C 1, B-D 5, C-E 2, D-E 1, D-F 2, E-F 6.

| Passo | Definitivo | Custos provisórios relevantes |
| ----- | ---------- | ----------------------------- |
| 1     | A (0)      | B 2, C 5                      |
| 2     | B (2)      | C 3 (por B), D 7              |
| 3     | C (3)      | E 5                           |
| 4     | E (5)      | D 6 (por E), F 11             |
| 5     | D (6)      | F 8 (por D)                   |
| 6     | F (8)      | —                             |

Caminho: A → B → C → E → D → F, custo 8. Protocolo que usa essa abordagem: **OSPF**.

::: lab routing

## Vetor de distância e Bellman-Ford

Cada roteador conhece apenas **seus vizinhos** e as distâncias que eles anunciam. Periodicamente, envia aos vizinhos seu vetor de distâncias. Cada um aplica a equação de **Bellman-Ford**:

```text
D_x(y) = mínimo sobre vizinhos v de { custo(x, v) + D_v(y) }
```

É distribuído, simples e com pouca memória, mas converge devagar e sofre do problema da **contagem ao infinito**: após uma falha, roteadores podem anunciar uns aos outros rotas que dependem do próprio enlace caído, aumentando a distância aos poucos. Técnicas como horizonte dividido e um "infinito" pequeno (16 no RIP) limitam o problema. Protocolo que usa essa abordagem: **RIP**.

## Comparação

| Critério            | Estado de enlace               | Vetor de distância               |
| ------------------- | ------------------------------ | -------------------------------- |
| Conhecimento        | Topologia completa             | Só vizinhos                      |
| Algoritmo           | Dijkstra                       | Bellman-Ford distribuído         |
| Convergência        | Rápida                         | Lenta                            |
| Mensagens           | Inundação de estados de enlace | Vetores periódicos para vizinhos |
| Erro de um roteador | Afeta o próprio cálculo        | Propaga-se pela rede             |
| Exemplo             | OSPF, IS-IS                    | RIP                              |

## Hierarquia

Na Internet, ninguém calcula rotas para o mundo inteiro com Dijkstra. Dentro de cada sistema autônomo usa-se um protocolo interior (OSPF, IS-IS); entre ASes, o **BGP**, baseado em políticas. Ver [Protocolos de roteamento](#learning/network/protocolos-de-roteamento).

## Relação com cibersegurança

Rotas injetadas por um roteador mal configurado ou comprometido podem desviar ou derrubar tráfego. Protocolos de roteamento devem usar autenticação entre vizinhos, e só interfaces voltadas a outros roteadores devem participar deles.

## Aplicação no NetAtlas

**Rotas** mostra o resultado prático das tabelas de roteamento: a sequência de roteadores até um destino autorizado.

## Perguntas de revisão

Q: Um pacote para 10.1.2.3 casa com 10.0.0.0/8 e 10.1.0.0/16. Qual rota é usada?
A: 10.1.0.0/16, por ser o prefixo mais longo.

Q: Qual algoritmo o OSPF usa para calcular rotas?
A: Dijkstra, sobre a topologia completa da área.

Q: O que é a contagem ao infinito?
A: O aumento gradual das distâncias anunciadas após uma falha em protocolos de vetor de distância, porque roteadores aprendem rotas uns com os outros em círculo.
