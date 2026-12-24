/**
 * Topologies for the topology diagram. Coordinates are in a 0–100 viewBox;
 * `links` connect node indexes. Bus and ring are drawn from their links too.
 */
export const topologies = {
  star: {
    name: "Estrela",
    nodes: [
      { x: 50, y: 50, label: "Switch", center: true },
      { x: 50, y: 12, label: "A" },
      { x: 86, y: 38, label: "B" },
      { x: 72, y: 86, label: "C" },
      { x: 28, y: 86, label: "D" },
      { x: 14, y: 38, label: "E" },
    ],
    links: [
      [0, 1],
      [0, 2],
      [0, 3],
      [0, 4],
      [0, 5],
    ],
    description:
      "Cada dispositivo tem um enlace próprio até um equipamento central (hoje, normalmente um switch). É a topologia física das LANs Ethernet atuais.",
    pros: "Falha em um cabo afeta só um dispositivo; fácil de ampliar e diagnosticar.",
    cons: "O equipamento central é um ponto único de falha.",
  },
  bus: {
    name: "Barramento",
    bus: true,
    nodes: [
      { x: 14, y: 28, label: "A" },
      { x: 38, y: 28, label: "B" },
      { x: 62, y: 28, label: "C" },
      { x: 86, y: 28, label: "D" },
      { x: 26, y: 76, label: "E" },
      { x: 50, y: 76, label: "F" },
      { x: 74, y: 76, label: "G" },
    ],
    links: [],
    description:
      "Todos compartilham um único meio. Era a topologia do Ethernet original sobre cabo coaxial: só um transmitia por vez, e colisões eram tratadas com CSMA/CD.",
    pros: "Pouco cabo e instalação simples.",
    cons: "Um rompimento no cabo derruba o segmento; colisões aumentam com o número de estações.",
  },
  ring: {
    name: "Anel",
    nodes: [
      { x: 50, y: 12, label: "A" },
      { x: 84, y: 34, label: "B" },
      { x: 78, y: 78, label: "C" },
      { x: 22, y: 78, label: "D" },
      { x: 16, y: 34, label: "E" },
    ],
    links: [
      [0, 1],
      [1, 2],
      [2, 3],
      [3, 4],
      [4, 0],
    ],
    description:
      "Cada nó liga-se a dois vizinhos, formando um ciclo. Aparece em tecnologias como Token Ring e FDDI e em anéis ópticos metropolitanos.",
    pros: "Acesso ao meio ordenado; anéis duplos toleram uma falha.",
    cons: "Em anel simples, uma falha interrompe o ciclo.",
  },
  mesh: {
    name: "Malha",
    nodes: [
      { x: 50, y: 12, label: "A" },
      { x: 86, y: 40, label: "B" },
      { x: 72, y: 86, label: "C" },
      { x: 28, y: 86, label: "D" },
      { x: 14, y: 40, label: "E" },
    ],
    links: [
      [0, 1],
      [0, 2],
      [0, 3],
      [0, 4],
      [1, 2],
      [1, 3],
      [1, 4],
      [2, 3],
      [2, 4],
      [3, 4],
    ],
    description:
      "Há vários caminhos entre os nós. Na malha completa, todos se ligam a todos: n nós exigem n(n−1)/2 enlaces. O núcleo da Internet é uma malha parcial de roteadores.",
    pros: "Redundância: o tráfego pode desviar de falhas.",
    cons: "Custo e complexidade crescem rapidamente com o número de nós.",
  },
  tree: {
    name: "Árvore",
    nodes: [
      { x: 50, y: 12, label: "Núcleo", center: true },
      { x: 26, y: 46, label: "Distr. 1", center: true },
      { x: 74, y: 46, label: "Distr. 2", center: true },
      { x: 12, y: 86, label: "A" },
      { x: 38, y: 86, label: "B" },
      { x: 62, y: 86, label: "C" },
      { x: 88, y: 86, label: "D" },
    ],
    links: [
      [0, 1],
      [0, 2],
      [1, 3],
      [1, 4],
      [2, 5],
      [2, 6],
    ],
    description:
      "Estrelas ligadas hierarquicamente. É o desenho comum de redes corporativas (núcleo, distribuição e acesso).",
    pros: "Escala bem e organiza o tráfego por níveis.",
    cons: "A falha de um nível superior isola os ramos abaixo dele.",
  },
};
