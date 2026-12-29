# Atlas — arquitetura

O Atlas é o assistente de Redes de Computadores do NetAtlas. Ele tem dois modos:

- **Atlas Conhecimento** (padrão, `#atlas`) — busca na base local e monta uma
  resposta com textos que já existem, com referências. Não usa modelo de
  linguagem, funciona offline e a interface diz que nada é gerado por IA.
- **Atlas IA** (opcional, `#atlas/conversa`) — respostas redigidas por um provedor
  generativo. Vem desligado e sem provedor; a aba só aparece se o servidor tiver
  um configurado.

Não há serviços pagos, APIs de nuvem, banco vetorial ou infraestrutura extra.

## Por que o modelo de linguagem local deixou de ser o padrão

Medições da primeira versão (28/12/2026) em um notebook com 7,5 GiB de RAM:

- o modelo de 2B ocupava cerca de 2,7 GB e exigia 3 GB livres;
- cada resposta levava ~84 s, com o primeiro trecho em ~30 s;
- o processo foi encerrado por falta de memória quatro vezes;
- 27 de 35 respostas foram parciais ou incorretas.

O conteúdo do NetAtlas já é revisado e cobre os assuntos principais. Mostrar o
trecho certo é mais rápido e mais confiável do que pedir a um modelo pequeno que
o reescreva.

## Fluxo

```text
Frontend React (#atlas)
  │  mesma origem, token em memória
  ▼
API FastAPI /api/v1/atlas/…  (RequestBoundary: token, limites, sem acesso remoto)
  │
  ├─ knowledge/answer ──► busca ──► answers.compose ──► resposta estruturada
  │                         │
  │                         ├─ textual: FTS5/BM25 + sinônimos (sempre)
  │                         ├─ semântica: Granite 97M em ONNX (se instalada)
  │                         └─ fusão por posição recíproca (RRF)
  │
  └─ chat ──► Atlas IA (desligado): AnswerProvider ──► Ollama experimental
                            │
SQLite privado (knowledge.sqlite3)
  ├─ livro importado pela CLI (páginas → trechos)
  ├─ artigos, protocolos, ajuda e glossário do NetAtlas
  └─ vetores dos trechos (tabela `embeddings`)
```

## Atlas Conhecimento

### Busca híbrida (`semantic.py`)

- A busca textual e a semântica são fundidas por posição (RRF, k = 10). As
  posições são contadas dentro de cada origem (livro, NetAtlas), porque nem o
  BM25 nem o cosseno são comparáveis entre elas: os textos curtos do NetAtlas
  pontuam sempre mais. Não há cota fixa.
- Trechos com cosseno abaixo de 0,755 são ignorados. Exercícios e entrevistas
  ficam só na busca textual.
- Na pergunta, só ela é vetorizada; os vetores dos trechos já estão no SQLite.
  A comparação com 2.746 vetores usa a biblioteca padrão.
- O modelo é carregado na primeira pergunta e liberado após 2 min sem uso. Com
  menos de 700 MB livres ele não é carregado.
- Sem o extra, o modelo, os vetores ou a memória, a busca textual responde
  sozinha e a tela informa o motivo.

### Resposta estruturada (`answers.py`)

1. Regras simples classificam a pergunta: definição, funcionamento, comparação,
   prática, bibliografia, estudo, plataforma ou interpretação.
2. Uma única página do NetAtlas é escolhida pelos conceitos da pergunta no
   título e nas palavras-chave e pela posição de seus trechos na busca.
3. Até três seções **inteiras** dessa página são exibidas. Frases de fontes
   diferentes nunca são costuradas.
4. Somam-se, quando existem: definição do glossário, ficha do protocolo, tabela
   de comparação, diagrama, laboratório, ferramenta e até quatro referências do
   livro (autores, edição, capítulo, seção, páginas, avisos do OCR).

Quando a página é apenas próxima do assunto, um aviso diz isso. Quando a
pergunta não cita nenhum conceito conhecido e nada é próximo em significado, o
Atlas diz que não encontrou resposta.

Valores na pergunta ("10% de perda", "HTTP 503") e resultados de diagnóstico são
lidos pelas regras de `web/src/interpret.js`, no navegador.

## Atlas IA e provedores

`llm.AnswerProvider` é a interface: `status`, `complete`, `chat`, `unload` e o
atributo `external`. A única implementação é o cliente do Ollama local, mantido
como experimental. O NetAtlas não o inicia nem carrega modelos.

Um provedor externo exigiria código novo e aprovação. A proteção já existe e
assume o pior caso: um provedor que não declare `external = False` recebe só
trechos do NetAtlas, com IPs e MACs removidos da pergunta e do histórico, sem
trechos do livro nem diagnósticos (`rag.answer_events`). Antes de integrar, é
preciso verificar na documentação oficial: gratuidade, limites, exigência de
cartão, cobrança, termos e privacidade. Nenhum provedor foi avaliado ainda.

## Módulos (`src/netatlas/atlas/`)

| Módulo | Responsabilidade |
| --- | --- |
| `extract.py` | `pdfinfo`/`pdftotext` por página, detector de qualidade da camada de texto, OCR local opcional (`pdftoppm` + `tesseract`), leitura do número no cabeçalho. |
| `documents.py` | Importação privada, deduplicação por SHA-256, processamento página a página com checkpoint, página impressa verificada/inferida, indexação, remoção, sincronização das fontes do NetAtlas. |
| `store.py` | Arquivo SQLite privado (0600, WAL), esquema, FTS5 com conteúdo externo, migração de colunas. |
| `chunking.py` | Normalização, remoção de cabeçalho corrido, hifenização, títulos numerados, trechos com sobreposição e sinalização de figuras/tabelas/fórmulas. |
| `synonyms.py` / `retrieval.py` | Conceitos com siglas e sinônimos, consulta FTS5 segura, ranking, deduplicação, orçamento de tokens e excertos. |
| `catalog.json` / `catalog.py` | Rotas, ferramentas, laboratórios, glossário e referências existentes, gerados a partir da área educacional. |
| `tools.py` | Recomendação determinística de ferramentas, artigos, protocolos e laboratórios. |
| `semantic.py` | Modelo de embeddings, geração retomável dos vetores, busca semântica e híbrida. |
| `answers.py` | Classificação da pergunta e resposta estruturada com conteúdos existentes. |
| `llm.py` | Interface `AnswerProvider` e cliente experimental do Ollama local: somente `http://` em loopback, sem proxy, modelos de nuvem recusados, contexto, threads, limite de resposta, timeout, cancelamento entre tokens, descarregamento. |
| `rag.py` | Critérios de busca insuficiente, reformulação (uma tentativa), fusão, contexto `[fonte-NN]`, validação da resposta, seleção de campos de diagnósticos, conversas em memória. |
| `evaluation.py` | Avaliação da recuperação contra o sumário do próprio livro e comparação com a reformulação. |
| `service.py` / `api.py` | Estado do Atlas no processo da API, trabalho em segundo plano e rotas REST. |
| `cli.py` | `netatlas knowledge …`. |

## Decisões

- **SQLite FTS5 separado do banco operacional.** O índice do livro tem outro
  tamanho e ciclo de vida; uma importação longa não deve disputar travas com o
  histórico de diagnósticos. Continua sendo SQLite, sem serviço novo.
- **Poppler e Tesseract como programas externos.** São chamados por
  subprocesso, com argumentos fixos, sem shell, com ambiente mínimo, timeout,
  sessão própria e uma thread de OCR. O PyMuPDF foi descartado por ser AGPL,
  incompatível com a distribuição MIT do NetAtlas; nenhuma dependência Python
  nova foi necessária para PDF.
- **OCR seletivo.** Só páginas cuja camada de texto é reprovada (glifos de uso
  privado, U+FFFD) passam por OCR. No PDF analisado, quase todas foram.
- **Busca lexical primeiro.** FTS5 com BM25, sinônimos e metadados atende
  perguntas de redes, que são ricas em siglas e termos técnicos. A busca
  semântica (autorizada em 29/12/2026) complementa as paráfrases e nunca é
  obrigatória.
- **Granite Embedding 97M Multilingual R2.** Apache-2.0, 384 dimensões, versão
  ONNX uint8 para AVX2. Roda com ONNX Runtime na CPU, sem PyTorch.
- **Catálogo gerado.** As rotas vêm do mesmo código que renderiza a área
  educacional; um teste falha se o catálogo ficar desatualizado.
- **Um worker e uma trava.** Processamento de documentos e geração do modelo
  nunca rodam ao mesmo tempo, para caber em ~8 GB de RAM.

## Atlas IA com o provedor experimental

Tudo abaixo só se aplica com `NETATLAS_ATLAS_AI_ENABLED=true`.

```text
pergunta original
  │
  ├─ acompanhamento sem termo técnico? → busca pelo assunto da conversa
  ▼
busca textual (FTS5) ── suficiente? ── sim ──────────────┐
  │ não (critérios abaixo)                               │
  ▼                                                      │
modelo local → termos técnicos (JSON, 1 tentativa)       │
  ▼                                                      │
segunda busca → fusão por posição recíproca (RRF, k=10)  │
  ▼                                                      ▼
até 4 trechos, ~1400 tokens, como blocos <fonte id="fonte-NN">
  ▼
modelo local responde à pergunta ORIGINAL (streaming)
  ▼
validação no backend → resposta + referências da base
```

### Critérios de resultado insuficiente (`rag.assess`)

A reformulação só acontece se pelo menos um destes for verdadeiro:

1. nenhum trecho encontrado (ou a pergunta não tem termos pesquisáveis);
2. pergunta com dois ou mais conceitos em que nenhum trecho contém todos eles;
3. os trechos do livro entre os quatro primeiros vêm, todos, de capítulos
   diferentes (três ou mais), sinal de que a busca não achou um assunto comum.

Há no máximo uma reformulação por pergunta (`MAX_REWRITES = 1`). A
reformulação recebe a pergunta e, num acompanhamento, o assunto anterior; deve
devolver de 2 a 6 termos curtos em JSON (`format` com esquema). Termos longos,
com URL ou fora do padrão são descartados. Os termos aparecem na interface. A
resposta sempre é gerada para a pergunta original. Os exemplos do prompt de
reformulação tratam de multiplexação e de correio eletrônico, assuntos que não
estão nos conjuntos de avaliação.

### Conteúdo em estudo

"Perguntar ao Atlas", nos artigos e protocolos, usa a mesma passagem em memória
dos diagnósticos (`atlas-handoff.js`) e abre o Atlas com a página como
contexto; nada é enviado antes de a pessoa escrever a pergunta. O pedido leva
só a rota (`content`); o backend a procura no catálogo (`catalog.study_page`) e
recusa rotas desconhecidas (HTTP 422). O título vira o assunto de perguntas
vagas ("explique este conteúdo") e um trecho da página fica sempre entre as
fontes, depois dos mais relevantes. O Atlas Conhecimento usa a mesma rota: em
uma pergunta vaga, a resposta é montada com a própria página.

### Apresentação da resposta

`atlas/answer-text.js` converte o Markdown do modelo em dados (listas, ênfase,
código, citações) e o React os exibe como texto, sem HTML. Links escritos pelo
modelo ficam só com o rótulo; LaTeX vira texto simples, sem renderizador de
fórmulas. Cada resposta do modelo traz o aviso de IA experimental, e a
classificação diz o que ela cita, não que está correta.

### Validação da resposta (`rag.validate_answer`)

- Citações `[fonte-NN]`, `(fonte-NN)` ou menções soltas ("a fonte-02") são
  normalizadas; identificadores que não correspondem a uma fonte enviada são
  removidos.
- Frases repetidas (laços do modelo pequeno) são removidas, além da
  penalidade de repetição na geração (`repeat_penalty` 1,15).
- Uma citação cuja frase compartilha menos de duas palavras de conteúdo com o
  trecho citado é removida. É uma verificação lexical: pega citações coladas em
  frases sem relação, mas não prova que a afirmação está correta.
- Números de página, capítulo e seção que não pertencem às fontes enviadas são
  trocados por `[não verificado]`. RFCs que não aparecem nos trechos recebem
  "(não confirmada nas fontes)".
- Título, autores, edição, capítulo, seção, páginas do PDF, página impressa e
  seu estado vêm da base, nunca do modelo. O contexto enviado ao modelo nem
  contém números de página.
- Classificação: `kurose`, `netatlas`, `kurose_e_netatlas` ou
  `conhecimento_geral` (nenhuma fonte citada). Quando a busca foi insuficiente,
  a resposta é marcada com evidências insuficientes.

### Recursos

| Parâmetro | Padrão | Variável |
| --- | --- | --- |
| Modelo | `qwen3-vl:2b-instruct` | `NETATLAS_ATLAS_MODEL` |
| Endereço | `http://127.0.0.1:11434` (só loopback) | `NETATLAS_ATLAS_OLLAMA_URL` |
| Contexto | 4096 tokens | `NETATLAS_ATLAS_NUM_CTX` |
| Resposta | 600 tokens | `NETATLAS_ATLAS_MAX_TOKENS` |
| Threads | 6 | `NETATLAS_ATLAS_NUM_THREAD` |
| Timeout | 240 s | `NETATLAS_ATLAS_TIMEOUT` |
| Manter carregado | 2 min | `NETATLAS_ATLAS_KEEP_ALIVE` |
| Atlas IA | desativado | `NETATLAS_ATLAS_AI_ENABLED` |

Antes de cada geração o backend lê `MemAvailable` em `/proc/meminfo`
(`service.ensure_memory`, usado pela API e pela CLI):

- modelo descarregado: exige 3 GB livres;
- modelo carregado: exige 1,5 GB; abaixo disso descarrega o modelo, espera até
  5 s pela saída do processo e volta a exigir 3 GB;
- se a memória não for suficiente, recusa com uma mensagem que sugere o Atlas
  Conhecimento (HTTP 503 na API).

Motivo medido em 28/12/2026: o `llama-server` iniciado pelo Ollama 0.40.14
guarda em RAM o estado de prompts anteriores ("prompt cache", cerca de
250 MiB por prompt de ~2.300 tokens, limite padrão de 8 GiB, sem variável de
ambiente documentada para reduzi-lo). Após 8 prompts distintos o processo
chegou a 4,1 GB e, com outros programas ocupando a memória e o swap, o kernel
o encerrou por falta de memória (OOM) três vezes durante a avaliação.
Descarregar o modelo libera esse cache; o servidor do Ollama continua ativo.

Uma geração por vez, na mesma trava do OCR e da indexação; antes de um
processamento de documento o modelo é descarregado. Cancelar fecha o fluxo e o
modelo para no token seguinte. O modelo roda no processo do Ollama, nunca no
FastAPI. Conversas ficam só na memória do processo (até 16, 10 mensagens cada,
expiram em 1 h); o modelo recebe apenas as duas perguntas anteriores, não as
respostas.
