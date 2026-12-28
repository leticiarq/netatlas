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
| 1 | Extração e avaliação do OCR | Amostra aprovada; OCR integral em execução (28/12/2026) |
| 2 | Gerenciamento privado dos documentos | Implementado (3ea5782); OCR integral em execução |
| 3 | Chunking e indexação FTS5 | Implementado (29a3eba); validação no livro pendente do OCR |
| 4 | Recuperação e avaliação | Implementado (dd19510); avaliação no livro pendente do OCR |
| 5 | Modo consulta | API e CLI implementadas (876e4b1); interface na etapa 8 |
| 6 | Integração Ollama | Pendente |
| 7 | RAG e referências | Pendente |
| 8 | Interface gráfica | Consulta e base de conhecimento (e260dc4); modo assistente pendente |
| 9 | Integração educacional e diagnósticos | Recomendações determinísticas (d98c621); “Explicar com Atlas” pendente |
| 10 | Testes, documentação e auditoria | Pendente |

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
- Testes: 467 Python, 47 Node.

## Observações do OCR em andamento

- Sumário (páginas físicas 19–24): o OCR perde o alinhamento das colunas em
  parte das páginas (números de seção separados de títulos e páginas). O
  sumário extraído cobre apenas parte das seções; a avaliação usa os títulos
  numerados do corpo do livro como referência principal.
- Contagens nas páginas 1–226 (capítulos 1–3): termos da tradução presentes,
  por exemplo “apresentação de três vias” (16), “janela de congestionamento”
  (21), “partida lenta” (26), “repetição seletiva” (5), “vazão” (103).

## Próximo passo

1. Terminado o OCR: `netatlas knowledge process <id>` (indexação com o código
   atual), relatório de páginas, verificação dos temas pedidos e
   `knowledge evaluate <id>`.
2. Só depois: etapa 6 (Ollama).
