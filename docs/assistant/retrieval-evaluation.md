# Atlas — avaliação da recuperação

Data: 28/12/2026. Base: livro de Kurose e Ross (6ª edição, OCR integral) e
conteúdo do NetAtlas (131 fontes). Busca com `limit=6` e orçamento de 2.400
tokens, igual ao planejado para o contexto do modelo. Este relatório contém
somente metadados (seções e páginas), nunca texto do livro.

## Critérios

A presença de resultados não basta. Cada pergunta foi julgada pela leitura dos
trechos recuperados:

- **PASS**: o primeiro trecho do livro, ou a maioria dos três primeiros, vem
  da seção que explica o conceito; no máximo dois trechos irrelevantes; as
  referências estão corretas.
- **PARTIAL**: a seção certa aparece, mas tarde ou incompleta (falta parte do
  conceito), ou há três ou mais trechos irrelevantes ou ruidosos.
- **FAIL**: nenhum trecho explicativo relevante do livro.

As referências foram conferidas com o relatório estrutural (`netatlas knowledge
structure`). As páginas impressas dos resultados caem dentro do intervalo que o
sumário dá para a seção em 25 de 25 casos verificáveis.

Na coluna Página, "imp." é a página impressa, (v) significa verificada e
(i) significa inferida.

## 19 perguntas de referência

| # | Pergunta | Trechos (livro + NetAtlas) | Capítulo | Página (1º relevante) | Relevância | Problemas encontrados | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | O que é uma rede de computadores? | 6 + 0 | 1 | PDF 30, imp. 6 (v), §1.1.3 | Baixa | §1.1 só aparece na 6ª posição; os outros são §1.2, história (§1.7) e abertura do capítulo. O livro não define "rede de computadores" isoladamente. | PARTIAL |
| 2 | O que é comutação de pacotes? | 5 + 1 | 1 | PDF 40–41, imp. 16–17 (i), §1.3.1 | Alta | Três trechos de §1.3.1 no topo; §1.4.1 e §1.7.1 são marginais. | PASS |
| 3 | O que é encapsulamento? | 4 + 2 | 1 | PDF 63–64, imp. 39–40 (i), §1.5.2 | Alta | Um trecho de §5.8 (resumo) é irrelevante. | PASS |
| 4 | Qual a diferença entre TCP e UDP? | 5 + 1 | 3 | PDF 162, imp. 138 (v), §3.1.2 | Alta | Um trecho de §3.3 é quase só a tabela aplicação × protocolo. | PASS |
| 5 | Como funciona o three-way handshake? | 4 + 2 | 3 | PDF 210, imp. 186 (i), §3.5.6 | Média | §3.5.6 só na 4ª posição, e só o trecho da etapa 3 (as etapas 1–2 ficam de fora); §2.7.2 é marginal. Os dois primeiros resultados (NetAtlas) são relevantes. | PARTIAL |
| 6 | Qual a diferença entre controle de fluxo e congestionamento? | 4 + 2 | 3 | PDF 222, imp. 198 (i), §3.7 | Alta | Cobre §3.7, §3.5.5 e §3.6.1, mais o artigo comparativo do NetAtlas; §3.5.3 é marginal. | PASS |
| 7 | O que é retransmissão? | 5 + 1 | 3 | PDF 204–205, imp. 180–181 (i), §3.5.4 | Alta | §3.4 (princípios) não aparece; dois trechos são pseudocódigo com linhas ilegíveis. | PASS |
| 8 | Como funciona o DNS? | 4 + 2 | 2 | PDF 120, imp. 96 (i), §2.5.1 | Média | Dois dos quatro trechos do livro são menções laterais (§8.1, figura de §1.5.1); §2.5.2 só na 6ª posição. | PARTIAL |
| 9 | Qual a finalidade do DHCP? | 4 + 2 | 4 | PDF 281, imp. 257 (v), §4.4.2 | Alta | Trechos do livro na 3ª e 4ª posições (os dois artigos do NetAtlas antes deles); §5.7.1 mostra o DHCP em uso. | PASS |
| 10 | O que é uma tabela de roteamento? | 6 + 0 | 4 | PDF 250–251, imp. 226–227 (i), §4.1.1 | Média | O livro chama a tabela do roteador de "tabela de repasse"; o topo é a tabela do RIP (§4.6.1); o trecho de §4.1.1 começa com ruído de figura. | PARTIAL |
| 11 | Como funciona ARP? | 4 + 2 | 5 | PDF 368–369, imp. 344–345 (v), §5.4.1 | Alta | Nenhum. | PASS |
| 12 | O que é CIDR? | 3 + 3 | 4 | PDF 275, imp. 251 (v), §4.4.2 | Alta | Metade dos trechos vem do NetAtlas (o livro tem só dois trechos fortes). | PASS |
| 13 | O que é NAT? | 4 + 2 | 4 | PDF 282, imp. 258 (i), §4.4.2 | Alta | A abertura do capítulo 4 é irrelevante. | PASS |
| 14 | Qual a diferença entre latência e throughput? | 5 + 1 | 1 | PDF 53, imp. 29 (i), §1.4.2 | Média | Só atraso (§1.4.1–1.4.3); a vazão (§1.4.4) não aparece entre os trechos do livro. | PARTIAL |
| 15 | Como funciona uma VLAN? | 4 + 2 | 5 | PDF 381, imp. 357 (v), §5.4.4 | Alta | Livro a partir da 3ª posição; OCR grafa "VLANSs". | PASS |
| 16 | O que é uma janela deslizante? | 4 + 2 | 3 | PDF 185, imp. 161 (i), §3.4.3 | Alta | §3.5.4 é marginal. | PASS |
| 17 | Como funciona o algoritmo de Dijkstra? | 5 + 1 | 4 | PDF 295, imp. 271 (v), §4.5.1 | Alta | §4.7.1 e §4.6.2 são irrelevantes. | PASS |
| 18 | Como funciona Bellman-Ford? | 5 + 1 | 4 | PDF 298, imp. 274 (i), §4.5.2 | Alta | §4.7.2 é irrelevante. | PASS |
| 19 | Qual a finalidade do TLS? | 4 + 2 | 8 | PDF 547–548, imp. 523–524 (v), §8.6 | Alta | A 6ª edição trata o tema como SSL; o Atlas deve informar a relação SSL/TLS. | PASS |

Resumo: 14 PASS, 5 PARTIAL, 0 FAIL. Pela métrica automática, a seção esperada
aparece em 1º lugar em 10/19 perguntas, entre os 3 primeiros em 17/19 e entre
os 6 primeiros em 19/19.

## Variantes em linguagem natural (não usadas para ajustar a busca)

| # | Pergunta | Seção esperada | Resultado | Status |
| --- | --- | --- | --- | --- |
| 20 | Quem são os sistemas finais e o que forma a Internet? | 1.1 | §1.1.2, §1.3.3, §1.1.1, §1.2 | PASS |
| 21 | Por que a internet usa comutação de pacotes em vez de circuitos? | 1.3 | §1.7.1, §4.2.3, §1.3.1, §1.3.2 | PASS |
| 22 | Como os cabeçalhos são adicionados em cada camada? | 1.5 | §5.4.4, §8.7.4, §4.2.1 — sem §1.5 | FAIL |
| 23 | Quando usar UDP em vez de TCP? | 3.1/3.3 | §3.3, §3.1.2 | PASS |
| 24 | Como o TCP estabelece uma conexão com SYN, SYNACK e ACK? | 3.5.6 | 4 trechos de §3.5.6 | PASS |
| 25 | O que acontece quando o receptor não dá conta do volume de dados enviado? | 3.5.5 | CDMA, CRC, SMTP… — sem §3.5.5 | FAIL |
| 26 | Como o TCP reage à perda de pacotes numa rede congestionada? | 3.6/3.7 | §3.6.2, §3.6 e VoIP (§7.3.3); sem §3.7 | PARTIAL |
| 27 | Temporizador e reenvio de segmentos perdidos | 3.4/3.5.4 | 4 trechos de §3.5.4 | PASS |
| 28 | Como o nome de um site vira um endereço IP? | 2.5 | §2.5.1 na 4ª e 6ª posições; cookies e BGP irrelevantes | PARTIAL |
| 29 | Como um computador obtém endereço IP automaticamente ao entrar na rede? | 4.4.2 (DHCP) | Trechos de NAT e firewall; DHCP só no NetAtlas (6ª posição) | FAIL |
| 30 | Como o roteador decide para qual saída enviar um datagrama? | 4.1–4.3 | §4.4.1, §4.2.2, §4.1 | PASS |
| 31 | Como descobrir o endereço MAC a partir do endereço IP? | 5.4.1 | §5.4.1 na 3ª posição; 1º resultado (UPnP) irrelevante | PARTIAL |
| 32 | Notação a.b.c.d/x e prefixos de rede | 4.4.2 | 1º resultado é um exercício; §4.4.2 em 2º | PARTIAL |
| 33 | Como vários dispositivos de casa compartilham um único IP público? | 4.4.2 (NAT) | Bluetooth, SIP, VLAN — sem NAT | FAIL |
| 34 | Atraso de propagação versus atraso de transmissão | 1.4 | §1.4.1, §1.4.3 e o artigo do NetAtlas | PASS |
| 35 | Redes locais virtuais em comutadores | 5.4.4 | 5 trechos de §5.4.4 | PASS |
| 36 | Go-Back-N e repetição seletiva | 3.4.3/3.4.4 | §3.4.3, §3.4.4, §3.4.2 | PASS |
| 37 | Algoritmo de roteamento de estado de enlace | 4.5.1 | §4.5, §4.5.1 | PASS |
| 38 | Vetor de distâncias e o problema da contagem ao infinito | 4.5.2 | 4 trechos de §4.5.2 | PASS |
| 39 | Como proteger uma conexão TCP com SSL? | 8.6 | 6 trechos de §8.6 | PASS |
| 40 | TCP congestion control slow start (inglês) | 3.7 | 4 trechos de §3.7 | PASS |
| 41 | comutacao de pacotes x comutacao de circuitos (sem acentos) | 1.3 | 5 trechos de §1.3.2 | PASS |
| 42 | Para que serve o ICMP? | 4.4.3 | 5 trechos de §4.4.3 | PASS |
| 43 | Diferença entre IPv4 e IPv6 | 4.4.4 | 4 trechos de §4.4.4 | PASS |
| 44 | Como funciona o quadro Ethernet? | 5.4.2 | §5.4.2 a partir da 3ª posição | PASS |
| 45 | O que é um firewall? | 8.9 | §8.9.1, §8.9.2 | PASS |
| 46 | Quais são as camadas da pilha de protocolos da Internet? | 1.5 | §1.5.2, §1.5.1 | PASS |
| 47 | HTTP persistente e não persistente | 2.2 | 5 trechos de §2.2.2 | PASS |

Resumo: 20 PASS, 4 PARTIAL, 4 FAIL.

## Conclusões

- Com o termo técnico (sigla, nome do protocolo ou termo da tradução), a
  recuperação é boa, inclusive em inglês, sem acentos e com sinônimos.
- As quatro falhas são paráfrases sem nenhum termo técnico: a busca lexical
  (FTS5/BM25) não liga "o receptor não dá conta" a "controle de fluxo". Não
  foram acrescentados sinônimos para essas frases, para não ajustar a busca ao
  conjunto de teste.
- Caminhos possíveis, a decidir: (1) no modo assistente, pedir ao modelo
  local já instalado que reescreva a pergunta em termos técnicos antes da
  busca, sem novo download; (2) busca semântica com um modelo local de
  embeddings, o que exige download e autorização prévia, com tamanho e licença
  verificados antes de propor.
- Fórmulas, tabelas e figuras continuam sinalizadas nos trechos. O Atlas deve
  avisar essas limitações em vez de reconstruir o conteúdo.

## Modo assistente: recuperação com reformulação (28/12/2026)

Mesma base, com os limites do modo assistente (4 fontes, 1.400 tokens) e a
regra de seleção atual (relevância normalizada por origem). Medida
automática: posição do primeiro trecho **do livro** na seção esperada entre
os 4 enviados ao modelo. Esta régua é mais estrita que a manual acima, porque
ignora trechos do NetAtlas e seções vizinhas corretas. Por isso a pergunta 1
(1.2 em vez de 1.1) e a 9 (tabela em 4.6.1) aparecem como "não encontrado"
aqui, embora tenham sido julgadas PASS na leitura manual.

A reformulação só acontece quando a busca original é insuficiente
(`rag.assess`): nenhum resultado, nenhum trecho cobrindo todos os conceitos
ou os trechos do livro espalhados por 3+ capítulos. No máximo uma tentativa
por pergunta. Os resultados das duas buscas são combinados por posição (RRF);
a pergunta original é sempre preservada.

| Conjunto | Perguntas | Reformuladas | Original: achou / 1º / até 2º | Com reformulação: achou / 1º / até 2º |
| --- | --- | --- | --- | --- |
| 19 de referência | 19 | 0 | — | — (nenhuma geração extra) |
| 28 variantes | 28 | 7 | 5 / 3 / 4 (das 7) | 4 / 2 / 4 |
| 17 novas (linguagem cotidiana) | 17 | 17 | 9 / 3 / 5 | 12 / 9 / 11 |
| 12 de validação (escritas antes da decisão) | 12 | 12 | 5 / 5 / 5 | 8 / 6 / 8 |
| **Total reformuladas** | | **36** | **19 / 11 / 14** | **24 / 17 / 23** |

Em 36 perguntas reformuladas: 12 melhoraram, 9 pioraram de posição e 15
ficaram iguais. Passaram a ser encontradas 8 (download lento com muita
gente, confirmações no Wi-Fi, assinatura digital, divisão em pacotes,
cookies, endereços 192.168, gateway/ARP, firewall). Deixaram de ser
encontradas 3 (MAC a partir do IP, tempo de propagação em 1.000 km, quem
decide o caminho): os termos do modelo desviaram o assunto ("velocidade do
som", "switch").

As quatro paráfrases que falhavam:

| Pergunta | Antes (sem IA) | Agora, original | Com reformulação |
| --- | --- | --- | --- |
| Como os cabeçalhos são adicionados em cada camada? | FAIL | não encontrado | não reformulada (critério não disparou) |
| O que acontece quando o receptor não dá conta…? | FAIL | não encontrado | não encontrado (termos: "erro de recepção", "rejeição do pacote") |
| Como um computador obtém endereço IP automaticamente…? | FAIL | 1º (efeito da nova regra de seleção) | 2º |
| Como vários dispositivos de casa compartilham um único IP público? | FAIL | não encontrado | não encontrado (termos: "rede Wi-Fi", "ponto de acesso") |

O exemplo da especificação ("o receptor não consegue acompanhar…") não foi
resolvido: o modelo de 2B não produziu "controle de fluxo" nem "janela de
recepção".

Tempo: reformulação mediana de 3,2 s (2,2–11,9 s; a maior inclui o
carregamento do modelo) e uma segunda busca de ~80 ms. Nas respostas, que
levam 40–140 s, isso representa 3–10% do total.

**Conclusão**: a reformulação vale o tempo nas perguntas em linguagem
cotidiana (1º lugar de 11 para 17 em 36) e não custa nada quando a busca
original é suficiente (nenhuma das 19 de referência foi reformulada). Ela não
resolve as paráfrases mais distantes e às vezes piora a posição. Uma busca
semântica local (modelo de embeddings) continua sendo a alternativa, mas
depende de download e de autorização.

## Busca textual, semântica e híbrida (29/12/2026)

`netatlas knowledge evaluate ID --modes`, com o Granite Embedding 97M R2 e os
limites do Atlas Conhecimento (8 resultados). Régua automática: posição, entre
os trechos **do livro**, do primeiro que está em uma seção esperada. Conteúdos
do NetAtlas não contam, então a régua subestima a utilidade da resposta.

Cada célula traz: 1º lugar / até 3º / encontrado.

| Conjunto | Perguntas | Textual | Semântica | Híbrida |
| --- | --- | --- | --- | --- |
| Referência | 19 | 15 / 18 / 19 | 17 / 17 / 18 | **18 / 18 / 19** |
| Variantes | 28 | 18 / 24 / 24 | 21 / 24 / 28 | **22 / 27 / 27** |
| Novas (linguagem cotidiana) | 17 | 3 / 10 / 11 | 7 / 9 / 11 | **7 / 11 / 12** |
| Validação | 12 | 5 / 5 / 5 | 2 / 5 / 8 | **6 / 7 / 8** |
| Generalização (escritas em 29/12) | 10 | 3 / 4 / 5 | 5 / 8 / 9 | **4 / 7 / 9** |
| **Total** | **86** | **44 / 61 / 64** | **52 / 63 / 74** | **57 / 70 / 75** |

Em relação à busca textual, a híbrida melhorou 26 perguntas, piorou 5 e manteve
55. Nenhuma das 19 de referência piorou. Duas deixaram de ser encontradas:
"Como garantir que os dados não foram alterados no caminho?" e "Por que dividir
uma mensagem grande em pacotes menores?".

Tempo mediano: textual 62 ms, semântica 52 ms, híbrida 160 ms (máximo 288 ms).

### O que foi ajustado e quando

- As 10 perguntas de generalização foram escritas antes da primeira execução.
  Nela, com 6 resultados e a fusão sem separar origens, a híbrida já fazia
  4 / 7 / 9 contra 3 / 4 / 5 da textual.
- Essa execução mostrou o livro perdendo posições para textos curtos do
  NetAtlas (referência em 1º lugar: 15 → 3). A fusão passou a contar posições
  dentro de cada origem. Pesos e valores de k foram comparados nos cinco
  conjuntos; como a diferença era pequena, ficaram os mais simples (pesos iguais, k = 10).
- Portanto nenhum conjunto é totalmente independente do desenho final.
- O corte de similaridade (0,755) fica logo acima do maior valor obtido por 8
  perguntas de outros assuntos (0,749). A menor similaridade máxima de uma
  pergunta de redes foi 0,751: a separação é estreita, e o corte foi calibrado
  nessas mesmas 8 perguntas.

### Perguntas que falhavam antes

| Pergunta | Textual | Híbrida |
| --- | --- | --- |
| O que é uma rede de computadores? | 6º | 6º |
| Como funciona o three-way handshake? | 2º | 1º |
| O que é uma tabela de roteamento? | 3º | 1º |
| Como funciona o DNS? | 1º | 1º |
| Qual a diferença entre latência e throughput? | 1º | 1º |
| Como os cabeçalhos são adicionados em cada camada? | não encontrado | 2º |
| O que acontece quando o receptor não dá conta do volume de dados enviado? | não encontrado | 3º |
| Como um computador obtém endereço IP automaticamente ao entrar na rede? | 1º | 1º |
| Como vários dispositivos de casa compartilham um único IP público? | não encontrado | não encontrado |

### Leitura das respostas estruturadas

As 86 perguntas e as 8 de outros assuntos também foram lidas pela página
escolhida. No conjunto de referência, a página corresponde ao assunto em todas.
Nas perguntas em linguagem cotidiana ainda há escolhas ruins, por exemplo
"O que impede que um pacote fique circulando para sempre na rede?" leva a
"unidades de dados", e não ao TTL. O aviso de conteúdo próximo cobre parte
desses casos, não todos: ele não aparece quando uma palavra comum da pergunta
("pacote", "roteador") está no título da página. As 8 perguntas de outros
assuntos ficam sem resposta.
