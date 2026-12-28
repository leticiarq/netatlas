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
| 1 | Extração e avaliação do OCR | Em andamento: `atlas/extract.py` + 18 testes; aguardando Tesseract |
| 2 | Gerenciamento privado dos documentos | Pendente |
| 3 | Chunking e indexação FTS5 | Pendente |
| 4 | Recuperação e avaliação | Pendente |
| 5 | Modo consulta | Pendente |
| 6 | Integração Ollama | Pendente |
| 7 | RAG e referências | Pendente |
| 8 | Interface gráfica | Pendente |
| 9 | Integração educacional e diagnósticos | Pendente |
| 10 | Testes, documentação e auditoria | Pendente |

## Amostra de OCR (etapa 1)

Páginas físicas: 1, 19, 30, 57, 77, 100, 121, 183, 250, 273, 381, 441, 524,
601, 641 — capa, sumário, texto corrido, figuras, fórmulas, tabelas e páginas
com proporções altas e baixas de glifos inválidos.

## Próximo passo

Instalar `tesseract-ocr` e `tesseract-ocr-por` (sudo, pela desenvolvedora),
executar a amostra e apresentar qualidade, tempo, CPU e memória.
