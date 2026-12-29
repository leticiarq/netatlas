# Atlas — arquitetura

O Atlas é o assistente de Redes de Computadores do NetAtlas. Ele tem dois modos:

- **Consulta** — pesquisa na base de conhecimento local e mostra onde cada
  assunto está (livro, capítulo, seção, páginas, artigos do NetAtlas). Funciona
  sem nenhum modelo de IA e não se apresenta como IA generativa. É o modo
  padrão da interface (`#atlas`); a conversa fica em `#atlas/conversa`.
- **Assistente (experimental)** — usa um modelo local executado pelo Ollama para redigir uma
  explicação original a partir de poucos trechos recuperados, com referências
  verificáveis. É opcional: sem Ollama, o NetAtlas e o modo consulta continuam
  funcionando.

Não há serviços pagos, APIs de nuvem, banco vetorial ou infraestrutura extra.

## Fluxo

```text
Usuário
  │
  ▼
Frontend React (#atlas, Configurações › Base de conhecimento)
  │  mesma origem, token em memória
  ▼
API FastAPI /api/v1/atlas/…  (RequestBoundary: token, limites, sem acesso remoto)
  │
  ▼
AtlasService ──────────────── trava única: OCR/indexação × geração
  │                     │
  ▼                     ▼
Recuperação            Provedor de modelo (somente na etapa do assistente)
(retrieval.py)          Ollama local em 127.0.0.1, nuvem desativada
  │
  ▼
SQLite FTS5 privado (knowledge.sqlite3)
  ├─ livro importado pela CLI (páginas → trechos)
  ├─ artigos, protocolos e ajuda do NetAtlas (Markdown do projeto)
  └─ glossário (catálogo gerado)
```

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
| `llm.py` | Cliente do Ollama local: somente `http://` em loopback, sem proxy, modelos de nuvem recusados, contexto, threads, limite de resposta, timeout, cancelamento entre tokens, descarregamento. |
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
  perguntas de redes, que são ricas em siglas e termos técnicos. Para
  paráfrases sem termo técnico, o modo assistente reformula a pergunta com o
  modelo local já instalado (decisão de 28/12/2026); embeddings não foram
  adicionados.
- **Catálogo gerado.** As rotas vêm do mesmo código que renderiza a área
  educacional; um teste falha se o catálogo ficar desatualizado.
- **Um worker e uma trava.** Processamento de documentos e geração do modelo
  nunca rodam ao mesmo tempo, para caber em ~8 GB de RAM.

## Modo assistente (etapas 6–7)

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
dos diagnósticos (`atlas-handoff.js`) e abre a conversa com a página como
contexto; nada é enviado antes de a pessoa escrever a pergunta. O pedido leva
só a rota (`content`); o backend a procura no catálogo (`catalog.study_page`) e
recusa rotas desconhecidas (HTTP 422). O título vira o assunto de perguntas
vagas ("explique este conteúdo") e um trecho da página fica sempre entre as
fontes, depois dos mais relevantes. Sem o modelo, o link para a consulta leva o
título como termo de pesquisa.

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
| Modo assistente | ativado | `NETATLAS_ATLAS_AI_ENABLED` |

Antes de cada geração o backend lê `MemAvailable` em `/proc/meminfo`
(`service.ensure_memory`, usado pela API e pela CLI):

- modelo descarregado: exige 3 GB livres;
- modelo carregado: exige 1,5 GB; abaixo disso descarrega o modelo, espera até
  5 s pela saída do processo e volta a exigir 3 GB;
- se a memória não for suficiente, recusa com uma mensagem que sugere o modo
  consulta (HTTP 503 na API).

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
