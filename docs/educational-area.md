# Área educacional e Central de ajuda

A área de **Conhecimento** ensina redes de computadores dentro do NetAtlas e liga
cada conceito às ferramentas operacionais. A **Central de ajuda** explica como
usar a plataforma. As duas fazem parte do frontend em `src/netatlas/web` e não
adicionam endpoints, dependências de runtime nem tráfego de rede.

## Navegação

A barra lateral organiza as telas em grupos recolhíveis. Todas as rotas usam
fragmentos (`#...`) e podem ser abertas diretamente.

| Grupo | Tela | Rotas |
| --- | --- | --- |
| Conhecimento | Aprender | `#learning`, `#learning/<categoria>`, `#learning/<categoria>/<artigo>` |
| Conhecimento | Protocolos | `#protocols`, `#protocols/<id>` |
| Conhecimento | Laboratórios | `#labs`, `#labs/<id>` (simulados), `#labs/real/<id>` (experimentos reais) |
| Conhecimento | Glossário | `#glossary`, `#glossary/<termo>` |
| Conhecimento | Referências | `#references`, `#references/<assunto>` |
| Suporte | Central de ajuda | `#help`, `#help/platform`, `#help/tools/<ferramenta>`, `#help/troubleshooting/<guia>` |

Rotas desconhecidas mostram "não encontrado" com um link de volta. O código da
área é carregado sob demanda (`React.lazy`) e não pesa no carregamento das
ferramentas.

## Conteúdo

| Item | Quantidade | Onde fica |
| --- | --- | --- |
| Artigos | 78, em 11 categorias | `knowledge/content/learning/<categoria>/<slug>.md` |
| Protocolos | 26 | `knowledge/content/protocols/<id>.md` |
| Laboratórios simulados | 17 | `knowledge/content/labs.js` e `knowledge/labs/*.jsx` |
| Experimentos reais | 12 | `knowledge/content/experiments.js` |
| Termos do glossário | 118 | `knowledge/content/glossary.js` |
| Referências | 113 | `knowledge/content/references.js` |
| Central de ajuda | 1 visão geral, 13 guias de ferramenta, 12 roteiros de solução de problemas | `knowledge/content/help/` |

As categorias seguem a abordagem top-down de Kurose e Ross: fundamentos,
arquitetura em camadas, aplicação, transporte, rede, enlace, física, desempenho,
redes sem fio, segurança e redes modernas. O texto é original, em português do
Brasil; exemplos, cálculos e figuras foram feitos para o NetAtlas, e não
reproduzidos de livros.

### Convenções editoriais

- Endereços de exemplo vêm dos blocos de documentação (RFC 5737, RFC 3849) e,
  quando o assunto exige, de blocos privados. Nunca são usados endereços reais.
- HTTPS é apresentado como HTTP sobre TLS; HTTP/3 como HTTP sobre QUIC, que roda
  sobre UDP. CSMA/CD aparece como mecanismo histórico do Ethernet half-duplex.
- Protocolos, padrões, tecnologias e serviços são distinguidos no campo `kind`.
  Portas são apresentadas como valores convencionais. Protocolos transportados
  diretamente pelo enlace ou pelo IP (Ethernet, ARP, NDP, IPv4, IPv6, ICMP,
  ICMPv6, OSPF) informam "Não usa portas". TCP e UDP definem os campos de porta.
- Quando um artigo cita uma ferramenta, descreve o que ela realmente faz. Por
  exemplo: Dispositivos lê o cache de vizinhos sem varredura; a Análise de
  pacotes tem filtros por protocolo, IP e porta, e não aceita expressões do
  Wireshark; o Monitoramento não exibe contadores de erro das interfaces.

## Formato dos arquivos

O conteúdo fica em Markdown com front matter simples, interpretado por
`knowledge/lib/markdown.js`. O parser gera estruturas de dados renderizadas por
componentes React. **Não existe caminho para HTML bruto**: tags aparecem como
texto, e links só aceitam rotas internas (`#...`) ou `https://`.

Subconjunto aceito:

- Front matter `chave: valor` e listas `[a, b]`. Listas longas podem continuar
  em linhas indentadas, como o Prettier as formata.
- Títulos `##` a `####`, parágrafos, listas `-` e `1.`, tabelas com linha
  separadora, blocos de código cercados, notas `>` e perguntas de revisão
  (`Q:` seguido de `A:`).
- Ênfase `**forte**`, `*itálico*` ou `_itálico_`, `` `código` `` e `[texto](destino)`.
- Diretivas em linha própria:
  - `::: diagram topology`, `::: diagram layers` e `::: diagram encapsulation`
  - `::: diagram header <ethernet|ipv4|ipv6|tcp|udp|icmp|dns|arp>`
  - `::: diagram sequence <arp|dhcp|dns|tcp|http|tls>`
  - `::: lab <id>` e `::: experiment <id>`

Campos do front matter:

- **Artigos:** `title`, `summary`, `order`, `level`, `keywords`, `protocols`,
  `labs` (ids de laboratório ou `real-<experimento>`), `tools` e `refs`.
- **Protocolos:** `acronym`, `name`, `category`, `kind`, `layer`, `purpose`,
  `transport`, `ports`, `header`, `sequence`, `related`, `refs`, `labs`,
  `tools`, `articles` e `keywords`.
- **Ajuda:** `title`, `summary`, `order`, `keywords`, `articles`, `labs`,
  `tools` e, nos guias de ferramenta, `tool`.

Para acrescentar conteúdo, crie o arquivo no diretório certo e rode `npm test`.
O teste `tests/frontend/knowledge-content.test.mjs` valida:

- o front matter e as diretivas;
- todos os links internos, referências, laboratórios, ferramentas e protocolos citados;
- a cobertura mínima por categoria e os 26 protocolos;
- a regra de portas;
- os 13 guias de ferramenta e os 12 roteiros de solução de problemas;
- os tamanhos dos cabeçalhos desenhados;
- a ausência de HTML bruto e de entidades HTML.

## Laboratórios e experimentos

Os **laboratórios simulados** rodam no navegador com modelos determinísticos
(`knowledge/lib/*-sims.js`, `subnet.js`, `physical.js`, `performance.js`,
`encapsulation.js`). Eles:

- não enviam tráfego e não alteram configurações;
- avançam só por ação do usuário;
- aparecem marcados como simulação na página;
- usam semente fixa quando há aleatoriedade, para que o resultado seja reproduzível.

Os **experimentos reais** reutilizam o formulário das ferramentas
(`EmbeddedDiagnostic`). Com isso valem os mesmos endpoints, campos, limites,
timeouts, consentimento obrigatório e autorização no servidor. Nada é executado
automaticamente, e destinos fora do escopo continuam sendo recusados pela API.

## Interpretação dos resultados

`src/interpret.js` lê os campos devolvidos pelo motor e escreve frases em quatro
grupos: fatos observados, causas possíveis, pontos inconclusivos e limitações.
Cada grupo vem acompanhado de links para estudo. A leitura é feita por regras
fixas, sem modelo de IA e sem inferência além dessas regras. Duas invariantes
são testadas em `tests/frontend/interpret.test.mjs`:

- ausência de resposta ICMP nunca leva à conclusão de que o equipamento está desligado;
- uma porta aberta nunca é descrita como vulnerabilidade.

## Links entre ferramentas e conteúdo

Cada ferramenta exibe o painel **Aprenda com esta ferramenta**, definido em
`src/learn-links-data.js`, com links para:

- o guia da ferramenta;
- o protocolo envolvido;
- o experimento real e a simulação;
- as referências.

Na direção contrária:

- artigos e protocolos listam as ferramentas onde o conceito pode ser observado;
- os guias da Central de ajuda têm o botão **Abrir \<ferramenta\>**.

O teste de conteúdo confere que todos esses destinos existem.

## Pesquisa

A pesquisa (`knowledge/lib/search.js`) roda localmente:

- ignora maiúsculas e acentos;
- casa prefixos de palavras;
- expande sinônimos entre português e inglês (por exemplo, "addressing" ↔ "endereçamento", "handshake" ↔ "aperto de mão");
- ordena por campo (sigla, título, palavras-chave, categoria, seções, resumo, corpo).

Não há rede, persistência nem modelo treinado.

## Acessibilidade

- Os diagramas são figuras com legenda.
- Os campos de cabeçalho podem ser selecionados por teclado.
- As etapas das sequências são botões.
- O estado selecionado é indicado por borda, sublinhado ou peso da fonte, nunca só por cor.
- O índice "Nesta página" fica ao lado do texto em telas largas e dentro do texto em telas estreitas.
- Animações respeitam `prefers-reduced-motion`.

O axe roda nas telas de conhecimento, em cada laboratório e em cada protocolo.

## Verificação das referências

Verificação feita em 24/12/2026, fora dos checks do repositório (os checks
não acessam a rede):

- Cada URL foi requisitada com `curl`, seguindo redirecionamentos.
- O status de cada RFC (substituída ou atualizada por) foi lido dos metadados
  JSON do RFC Editor.

| Resultado | Referências |
| --- | --- |
| HTTP 200 | 111 de 113, entre elas todas as 83 RFCs |
| HTTP 202 após redirecionamento do DOI para o IEEE Xplore | Shannon (1948) e Nyquist (1928); marcadas como `restricted`, pois o texto completo pode exigir assinatura |
| HTTP 403 (bloqueio de acesso automatizado) | Três páginas de aprendizado da Cloudflare; **não foram incluídas** |

RFCs substituídas, identificadas pelos metadados:

- 8446 → 9846: a RFC 9846 é a referência principal de TLS 1.3, e a 8446 aparece como histórica.
- 5246 → 8446/9846.
- 2818 → 9110.
- 7042 → 9542.
- 8415 → 9915.

As referências indicadas na especificação que foram substituídas aparecem com
uma observação de status. Os assuntos, tipos, idiomas, níveis e a informação de
gratuidade estão em `references.js`. O teste exige que todos os links sejam
`https`, sem duplicatas.

## Screenshots

Capturas reais do build de produção estão em
[screenshots/educational-area](screenshots/educational-area/), em 1440×900,
768×1024 e 390×844. Foram feitas com a mesma ponte ASGI dos testes, sem servidor
HTTP e sem sondas de rede. O resultado TLS da tela Segurança vem da fixture
sintética de observação dos testes, não de um servidor real. Uma varredura das
178 rotas nas três larguras não encontrou rolagem horizontal da página.
Durante essa varredura apareceram e foram corrigidos três defeitos de layout:

- a grade de fatos dos protocolos;
- a lista de etapas dos laboratórios de DHCP e TLS;
- a tabela de regras do firewall no celular.

## Limitações

- O pacote da área tem cerca de 790 kB minificados (247 kB com gzip), quase todo
  de texto em Markdown. A pesquisa precisa de todo o conteúdo, por isso ele é
  carregado junto, num único pacote sob demanda. O Vite avisa sobre pacotes
  acima de 500 kB; o aviso foi mantido.
- Os artigos não substituem um livro-texto. As referências indicam onde
  aprofundar.
- Não há assistente de IA nesta etapa.
