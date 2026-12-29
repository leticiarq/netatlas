# Atlas — estado da implementação

Arquivo de acompanhamento para retomar o trabalho. Atualizado ao fim de cada
etapa. Somente fatos verificados; pendências ficam explícitas.

Branch: `feat/atlas-rag-assistant`, criada de `origin/main` em b600855 (merge do
PR #14, árvore idêntica a `feat/educational-platform`). Sem push.

## Decisões aprovadas (28/12/2026)

- OCR local com Tesseract (`por`), somente em páginas com camada de texto
  reprovada. Amostra de 10–15 páginas avaliada **antes** do OCR integral.
- Ollama apenas local, nuvem desativada (`OLLAMA_NO_CLOUD=1` via systemd,
  aplicado pela desenvolvedora). Sem modelos remotos nem fallback externo.
- Modelo inicial: `qwen3-vl:2b-instruct` (já instalado). Nenhum download sem
  autorização.
- Importação do PDF somente pela CLI nesta versão; `RequestBoundary` não muda.
  A interface consulta documentos e acompanha a indexação.
- Recursos: uma página por vez, checkpoints, OCR e geração nunca simultâneos,
  uma geração por vez, contexto reduzido.

## Baseline (antes de qualquer mudança)

pytest 331 ✓ · ruff check ✓ · ruff format ✓ · npm test 45 ✓ · eslint ✓ ·
prettier ✓ · build ✓ · Playwright 13 ✓. Node local 20.20.2; o projeto declara
`>=22.18.0` (pendente de análise na etapa 10; requisito não será alterado).

## PDF do Kurose (verificado localmente; nunca versionado)

660 páginas, 220.542.245 bytes, PDF 1.4, sem criptografia nem JavaScript,
produzido por "Skia/PDF" (impressão do Firefox), ~6.100 fontes Type 3.
A camada de texto é **inadequada**: 47% dos caracteres não-espaço são glifos
de uso privado (U+E000–U+F8FF); 620 de 652 páginas com texto têm >20%.

## Etapas

| # | Etapa | Estado |
| --- | --- | --- |
| 1 | Extração e avaliação do OCR | Concluída: 660 páginas por OCR, sem falhas (28/12/2026) |
| 2 | Gerenciamento privado dos documentos | Implementado (3ea5782); correção de página impressa (369b9b6) |
| 3 | Chunking e indexação FTS5 | Implementado e validado no livro (29a3eba, 9ffb4c2, 9c00678) |
| 4 | Recuperação e avaliação | Aprovada; seleção normalizada por origem (a061a7a) |
| 5 | Modo consulta | API, CLI e interface (876e4b1, e260dc4) |
| 6 | Integração Ollama | Implementada (a1b8e7d); proteção de memória (f54bac6, 42b45b5) |
| 7 | RAG e referências | Implementado (a1b8e7d, 19f98a8, b70a0ab, 1e83fe6) |
| 8 | Interface gráfica | Conversa, consulta, base de conhecimento (0d7b229) |
| 9 | Integração educacional e diagnósticos | Recomendações; "Explicar resultado com Atlas" nos resultados de diagnóstico e de segurança (0d7b229) |
| 10 | Testes, documentação e auditoria | Concluída; primeira versão aprovada em 28/12/2026, ajustes finais abaixo |

## Ambiente verificado (28/12/2026, após intervenção da desenvolvedora)

- Tesseract 5.3.4 com `por`, `eng`, `osd`; `ocr_available()` = True.
- Ollama 0.40.14: override `/etc/systemd/system/ollama.service.d/no-cloud.conf`
  com `OLLAMA_NO_CLOUD=1`; log do serviço: `Ollama cloud disabled: true`.
  `/api/tags` lista só os dois modelos locais, sem `remote_host`.
- Licença do Qwen3-VL-2B-Instruct: Apache-2.0 (model card no Hugging Face; a
  página do Ollama não informa licença). Tag instalada = digest afc393e3572c.
  A tag `qwen3-vl:2b` sem sufixo aparenta ser a variante "thinking": usar
  somente `qwen3-vl:2b-instruct`.

## Amostra de OCR (etapa 1) — concluída

Páginas físicas: 1, 19, 30, 57, 77, 100, 121, 183, 250, 273, 381, 441, 524,
601, 641 — capa, sumário, texto corrido, figuras, fórmulas, tabelas, índice
remissivo. Execução serial, `nice -n 10`, sem modelo carregado (`/api/ps`
vazio), cada página em um processo medido com `/usr/bin/time`.
Renderização `pdftoppm -gray -scale-to 2800` (~316 dpi) + `tesseract -l por`,
`OMP_THREAD_LIMIT=1`.

Medições reais:

- Tempo por página (render + OCR): média 4,03 s, mínimo 1,96 s, máximo 5,37 s.
  Camada de texto original: 0,07–0,18 s por página.
- CPU: 97–99% de **um** núcleo (máquina com 12 threads lógicas).
- Pico de memória (RSS máximo entre processos): 95–108 MB.
- Saída: ~1–3,4 mil caracteres por página.

Qualidade:

- Camada original: só 19,9% dos tokens livres de glifos inválidos. Termos da
  amostra encontrados na camada vs. OCR: "pacote" 1 vs 42, "protocolo" 6 vs 40,
  "enlace" 2 vs 34, "roteador" 0 vs 18, "transmissão" 0 vs 11.
- OCR: 0% de glifos inválidos; 36 de 669 linhas (5,4%) são ruído, concentradas
  em figuras e equações destacadas.
- Prosa, títulos de seção (`5.4.4 Redes locais virtuais (VLANs)`), legendas,
  siglas, nomes de host e valores com unidades: corretos.
- Tabelas simples saem linha a linha legíveis (Tabela 5.1); sem estrutura de
  colunas.
- Fórmulas: perdem subscritos e expoentes (`R_s < R_c` → `R <R`,
  `2,5·10^8` → `2,5:10º`); equações destacadas viram ruído. Precisam ser
  sinalizadas como não interpretáveis, nunca reconstruídas.
- Rótulos dentro de figuras viram fragmentos.
- 27 hifenizações de fim de linha na amostra → a normalização deve juntá-las.
- Cabeçalho corrido: números grandes e finos são mal lidos pelo OCR
  ("1 59", "9/", "240" em vez de 249).

Página impressa: a camada original preserva os dígitos do cabeçalho em 270
páginas; 265 concordam com **impressa = física − 24**, em sequências contínuas
de 26 a 658. Regra adotada: a página impressa só é gravada quando âncoras
independentes (camada de texto e/ou OCR) com o mesmo deslocamento cercam a
página; caso contrário fica ausente. Páginas pré-textuais (romanos) ficam sem
página impressa.

Estimativa do OCR integral (~655 páginas, excluindo as vazias confirmadas):
4,03 s × 655 ≈ 44 min; usando o máximo observado, ≈ 59 min. Um núcleo,
~110 MB. Texto resultante estimado em ~2 MB.

## Etapa 2 — gerenciamento privado (implementado)

- `netatlas knowledge import|list|status|process|enable|disable|remove`.
- Diretório privado: `NETATLAS_KNOWLEDGE_DIR` ou
  `~/.local/state/netatlas/knowledge` (0700), com `documents/<id>.pdf` (cópia
  0600; o original não é alterado), `work/` (temporários de OCR, removidos a cada
  página) e `knowledge.sqlite3` (WAL, 0600). Fora do repositório.
- SHA-256 identifica duplicatas; importação idêntica não copia nem processa.
- Validação: extensão `.pdf`, arquivo regular, limite padrão de 256 MiB,
  assinatura `%PDF-`, PDF corrompido ou criptografado recusado.
- Uma página por vez, checkpoint por página no SQLite; Ctrl-C pausa após a
  página atual (filhos em sessão própria); páginas com falha são repetidas na
  retomada; páginas concluídas não. Lock de worker único (CLI/API).
  Prioridade `nice 10`; OCR com `OMP_THREAD_LIMIT=1`.
- Página impressa: `verified` (leitura do cabeçalho corroborada por vizinhas
  com o mesmo deslocamento) ou `inferred` (entre duas âncoras verificadas com o
  mesmo deslocamento, até 20 páginas). Sem evidência: somente a página física.
- Remoção apaga a cópia privada e as páginas e mantém um registro `removed`;
  reimportar o mesmo arquivo reativa o registro.
- CI instala `poppler-utils` para os testes com PDFs sintéticos.
- Testes: 385 no total (54 novos do Atlas até aqui).

## Etapas 3–5 — o que existe (28/12/2026)

- `atlas/chunking.py`: remove cabeçalho corrido, junta hifenização de fim de
  linha (mantém compostos legítimos e `Accept-Language`), descarta e conta
  linhas de destroço do OCR, sinaliza `figure`, `table`, `formula`,
  `unreadable`, `ocr`. Títulos numerados aceitos só na maior cadeia crescente
  (sumário e referências cruzadas não reiniciam a estrutura); páginas com ≥6
  linhas numeradas são tratadas como sumário. Alvo 350, máximo 600 tokens,
  sobreposição 60; estimativa 1 token = 3 caracteres.
- `store.py`: `chunks` + `chunks_fts` (FTS5 com conteúdo externo, triggers);
  colunas `origin`/`route` com migração por `ALTER TABLE`.
- `retrieval.py` + `synonyms.py`: conceitos com siglas e sinônimos PT/EN
  (vocabulário da tradução), termos sempre entre aspas e parâmetros ligados,
  BM25 com peso de título, prioridade, cobertura, deduplicação, orçamento.
- `catalog.json` (gerado por `npm run atlas:catalog`, verificado por teste) e
  `catalog.py`: 131 fontes do NetAtlas (artigos, protocolos, ajuda, glossário).
- `evaluation.py`: 19 perguntas; confere páginas contra o sumário do livro.
- API `/api/v1/atlas/...` (status, documentos, reindexar/retomar/cancelar,
  remover com confirmação, limpar índice, verificar, sincronizar, pesquisar).
  `NETATLAS_ATLAS_ENABLED`, `NETATLAS_KNOWLEDGE_DIR`.
- CLI: `netatlas knowledge import|list|status|process|reindex|enable|disable|
  remove|sync|check|search|evaluate`.
- Testes: 505 Python, 47 Node, 14 Playwright.

## Importação integral do livro (28/12/2026)

Documento `17e57448235d45c8a1c027f189d15b43`, importado pela CLI definitiva.

- 660 páginas processadas: 0 pela camada de texto (todas reprovadas pelo
  detector), 660 por OCR, 0 falhas. 652 `ok`, 3 `sparse` (1, 3, 5: capa e
  folha de rosto), 5 `empty` (2, 4, 8, 10, 659: páginas em branco).
- Tempo: 49 min 37 s de relógio (média 4,50 s/página, mediana 4,39 s, máximo
  10,51 s); 99% de um núcleo; pico de memória 110 MB. Indexação: 2,3–3,4 s,
  ~50 MB.
- Arquivos privados: cópia do PDF 220.542.245 bytes; `knowledge.sqlite3`
  12.025.856 bytes (páginas, trechos, FTS5 e conteúdo do NetAtlas); diretório
  inteiro 232.568.101 bytes; `work/` vazio.
- Texto: 2.222.419 caracteres extraídos; 1.851 trechos (média 419 tokens,
  máximo 600); 2.033 linhas de destroço descartadas e contadas.
- Página impressa: 361 verificadas, 272 inferidas, 27 indisponíveis (1–25 em
  algarismos romanos e 659–660). Todas com deslocamento 24.
- Legibilidade (palavras que aparecem ≥3 vezes no livro): 96,6% no livro;
  95,9–98,5% nas seções dos 16 temas pedidos.

### Defeitos encontrados e corrigidos com testes

- Leitura sistemática "16x" → "15x" no cabeçalho fazia 9 páginas parecerem
  verificadas com número errado: leituras agora seguem a ordem das páginas.
- Títulos de capítulo 4, 5, 6 e 9 vinham só do sumário (desalinhado): agora
  vêm do cabeçalho corrido do corpo, com o sumário como complemento.
- Abertura de capítulo herdava a última seção do capítulo anterior.
- Índice remissivo e referências entravam nos resultados: marcados
  `navigation`/`bibliography` e excluídos da busca.
- Exercícios, problemas, Wireshark Labs e entrevistas: rotulados e com peso
  menor na busca.
- Corte SQL antes da prioridade deixava o livro fora dos candidatos; o
  conteúdo do NetAtlas ocupa no máximo 1/3 das vagas enquanto houver trechos
  do livro.
- Trechos distintos da mesma página eram descartados como duplicados.
- Títulos em maiúsculas, títulos quebrados em duas linhas e título terminado
  em ano ("1.7.4 … década de 1990").

### Estrutura (`netatlas knowledge structure`)

228 seções no corpo; 9 capítulos com título. Lacunas documentadas, sem
correção por adivinhação: 4.2 (número separado do título pelo OCR), 7.4.1
(lido "7.41"), 7.5.1 (número isolado, título ausente). Sumário: 103 entradas
lidas (páginas 21, 22 e 24 perderam o alinhamento); onde há as duas fontes, a
página impressa coincide em 95 de 97 seções; as 2 divergências e 4 números
("2.74", "71.1", "74.2", "75.3") são erros de OCR do próprio sumário.

### Avaliação da recuperação

Ver `docs/assistant/retrieval-evaluation.md`. 19 perguntas: 14 PASS,
5 PARTIAL, 0 FAIL. 28 variantes: 20 PASS, 4 PARTIAL, 4 FAIL (paráfrases sem
termo técnico — limite da busca lexical).

## Etapas 6–9 — modo assistente (28/12/2026)

- `atlas/llm.py`: cliente Ollama somente loopback (sem proxy, sem modelos
  "cloud", sem download), streaming NDJSON, cancelamento entre tokens,
  prazo total, descarregamento (`keep_alive 0`). Um fluxo que termina sem a
  mensagem final é tratado como falha (o modelo morreu durante a resposta).
- `atlas/rag.py`: avaliação da busca original; no máximo 1 reformulação
  (termos em JSON validado); fusão RRF; contexto com fontes marcadas como
  dados; validação da resposta (citações, números sem apoio, RFCs, cópia de
  20+ palavras do livro, repetições, alegação de execução); respostas fixas
  do sistema para pedidos de executar operações ou revelar instruções.
- `atlas/service.py`: uma geração por vez, compartilhando a trava do OCR;
  `ensure_memory` (3 GB para carregar; com o modelo carregado e menos de
  1,5 GB, descarrega antes); conversas em memória (16, 1 h, 10 turnos).
- API: `GET /atlas/model`, `POST /atlas/chat` (NDJSON), `/chat/cancel`,
  `/diagnostic/preview`, `DELETE /atlas/conversations/{id}`.
- CLI: `netatlas knowledge ask PERGUNTA [--then MSG]`, `evaluate ID --rewrite`.
- Interface: abas Consulta (sem IA) / Conversa (IA experimental) / Base de conhecimento;
  "Explicar resultado com Atlas" com prévia e confirmação dos campos.

### Avaliações

- Respostas: `docs/assistant/answer-evaluation.md` — 37 respostas:
  8 corretas, 22 parciais, 5 incorretas, 2 do sistema. Primeiro token
  ~30 s (3 s em acompanhamentos com o modelo carregado), total ~84 s, 8 tokens/s.
- Recuperação com reformulação: `docs/assistant/retrieval-evaluation.md` —
  em 36 perguntas reformuladas, trecho certo no 1º lugar de 11 para 17;
  3 das 4 paráfrases antigas continuam falhando.

### Defeitos encontrados na avaliação real e corrigidos com testes

- OOM do `llama-server` (4 vezes): cache de prompts do Ollama em RAM →
  verificação de memória e liberação do modelo (42b45b5). Depois: 0 OOM.
- Essa verificação media a memória cedo demais e recusava respostas que
  cabiam (527637b): espera de até 5 s pela saída do processo.
- A suíte do navegador dependia da memória livre da máquina: isolada.
- O modelo simulou um `ping` com resultado inventado → resposta fixa do
  sistema, sem o modelo (1e83fe6).
- Resposta cortada pela morte do modelo exibida como completa (b70a0ab).
- Trechos longos copiados do livro (b70a0ab); laços de repetição (f54bac6).

### Testes

| Suíte | Baseline (etapa 5) | Etapa 10 (28/12/2026) |
| --- | --- | --- |
| pytest | 505 | 610 (279 do Atlas), 0 falhas |
| npm test | 47 | 49, 0 falhas |
| Playwright | 14 | 17, 0 falhas |
| ruff check / format, ESLint, Prettier, build | ✓ | ✓ |

As suítes usam modelos simulados (FakeModel/FakeClient em Python,
SyntheticModel no Playwright) e não fazem operações de rede. Resultados com o
modelo real estão somente em `answer-evaluation.md`.

## Ajustes finais da primeira versão (28/12/2026)

Aprovada pela desenvolvedora como primeira versão funcional. Depois disso:

- Histórico local da branch reescrito (não publicado) para retirar um trecho
  do livro usado em um teste; o conteúdo final dos arquivos não mudou e os
  hashes citados aqui são os novos.
- "Perguntar ao Atlas" em artigos e protocolos.
- Consulta como modo padrão; conversa com IA marcada como experimental, com
  aviso de possíveis erros.
- Markdown das respostas e dos trechos do NetAtlas exibido sem marcação crua;
  citação cortada no fim (`[fonte-0`) removida.

Regressão final: pytest 626 (295 do Atlas), npm test 56, Playwright 19, ruff,
ESLint, Prettier e build, todos sem falhas. A avaliação das 37 respostas não
foi repetida. O contexto da página de estudo foi testado com modelos
simulados, não com o modelo real: na hora da conferência havia cerca de 2,3 GB
livres, menos que os 3 GB exigidos para carregá-lo.

## Atlas Conhecimento sem modelo de linguagem (29/12/2026)

Refatoração pedida pela desenvolvedora: o modelo local consumia memória demais e
respondia devagar e com erros. A base não foi refeita: mesmas 660 páginas, 1.851
trechos do livro e 1.078 do NetAtlas, sem novo OCR.

- `semantic.py`: Granite Embedding 97M R2 (Apache-2.0, ONNX uint8), autorizado
  em 29/12/2026 como extra opcional. 2.746 trechos com vetor; 183 de índice,
  sumário e bibliografia ficam de fora.
- `answers.py`: classificação e resposta estruturada.
- `llm.AnswerProvider`: interface do Atlas IA. `NETATLAS_ATLAS_AI_ENABLED` passou
  a `false`. O código do Ollama ficou como experimental e nenhum modelo
  instalado foi apagado.
- Interface: Atlas Conhecimento como padrão; aba do Atlas IA só com provedor
  configurado. "Perguntar ao Atlas" e "Explicar resultado com Atlas" abrem o
  Atlas Conhecimento.

### Medições na API real (i5-1235U, 7,5 GiB de RAM)

| | Antes (qwen3-vl 2B) | Agora |
| --- | --- | --- |
| API em repouso | não medido | 58 MiB |
| Durante buscas textuais | não medido | 62 MiB |
| Pico na pergunta | ~2,7 GB só do modelo | 511 MiB no total (+453) |
| 2 min depois | — | 129 MiB |
| Tempo por resposta | ~84 s (1º trecho ~30 s) | ~0,19 s; 2,4 s ao carregar |
| Livre exigido | 3 GB | 0,7 GB (senão, busca textual) |

Arquivos adicionais: modelo 124 MB, dependências ~154 MB, vetores +4,4 MB na base.

Recuperação (86 perguntas): seção certa em 1º lugar de 44 para 57; encontrada de
64 para 75. Detalhes em `retrieval-evaluation.md`.

### Testes

pytest 697, npm test 58, Playwright 20, ruff check e format, ESLint, Prettier e
build, sem falhas. Os testes usam um modelo de embeddings simulado; o modelo real
foi usado só nas medições e na avaliação.

### Encerramento da primeira versão

Aprovada pela desenvolvedora em 29/12/2026. Verificado antes do encerramento:

- Instalação refeita em um clone limpo com os comandos do README, sem o extra
  `semantic`, sem modelo e sem Ollama: build e suítes passam.
- Com conexões de rede bloqueadas no processo, o Atlas Conhecimento responde.
- Histórico da branch comparado com o texto do livro (sequências de 8 palavras):
  só coincidem títulos de seção, o título do livro e termos técnicos. Nenhum
  PDF, banco, vetor ou modelo foi versionado.
- Nenhum provedor externo está integrado. Os riscos de uma integração futura
  estão em `security.md`.

## Limitações conhecidas

Atlas Conhecimento:

- Paráfrases distantes ainda falham: 11 das 86 perguntas não trazem a seção
  esperada do livro, e em linguagem cotidiana a página escolhida às vezes é a
  errada, nem sempre com aviso.
- A separação entre "assunto de redes" e "outro assunto" é estreita (0,751 contra
  0,749 de similaridade) e foi calibrada com poucas perguntas.
- As respostas dependem do que existe nos conteúdos do NetAtlas; do livro só
  aparecem a localização e excertos curtos.
- A busca semântica exige AVX2 e foi testada apenas em Linux x86-64.
- Depois de liberar o modelo, o processo fica com ~70 MiB a mais que no início.

Atlas IA experimental (desligado por padrão):

- Qualidade técnica limitada do modelo de 2B: 27 de 35 respostas parciais ou
  incorretas na avaliação.
- O cancelamento é imediato na tela, mas o servidor só para no próximo token.
  Se a pessoa cancelar durante a leitura do prompt (20–50 s), uma nova
  pergunta recebe "o Atlas está ocupado" até ela terminar (observado com o
  modelo real).
- "Explicar resultado com Atlas" existe nos resultados da página de
  diagnósticos e da verificação de segurança; dispositivos, monitoramento e
  análise de pacotes não têm o botão.
- O critério de evidência insuficiente dispara em quase toda pergunta longa
  em linguagem natural.
- Números de figura citados pelo modelo não são verificados.
- Fórmulas aparecem como texto simples.
- Limitar o cache de prompts do `llama-server` exigiria mudança no serviço
  do Ollama (sem variável documentada em 0.40.14); decisão da desenvolvedora.
- Node local 20.20.2 abaixo do requisito `>=22.18.0` (requisito mantido).

## Melhorias futuras

Sem compromisso de prazo.

- Provedor generativo externo, com aprovação e verificação prévia de custo,
  limites, termos e privacidade.
- Paráfrases distantes.
- Ampliação da integração com diagnósticos.
