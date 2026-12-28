# Atlas — arquitetura

O Atlas é o assistente de Redes de Computadores do NetAtlas. Ele tem dois modos:

- **Consulta** — pesquisa na base de conhecimento local e mostra onde cada
  assunto está (livro, capítulo, seção, páginas, artigos do NetAtlas). Funciona
  sem nenhum modelo de IA e não se apresenta como IA generativa.
- **Assistente** — usa um modelo local executado pelo Ollama para redigir uma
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
| `evaluation.py` | Avaliação da recuperação contra o sumário do próprio livro. |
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
  perguntas de redes, que são ricas em siglas e termos técnicos. Busca semântica
  pode ser avaliada depois, se a avaliação mostrar necessidade.
- **Catálogo gerado.** As rotas vêm do mesmo código que renderiza a área
  educacional; um teste falha se o catálogo ficar desatualizado.
- **Um worker e uma trava.** Processamento de documentos e geração do modelo
  nunca rodam ao mesmo tempo, para caber em ~8 GB de RAM.
