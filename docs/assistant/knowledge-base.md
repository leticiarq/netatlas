# Atlas — base de conhecimento

A base fica em `~/.local/state/netatlas/knowledge/` (ou em
`NETATLAS_KNOWLEDGE_DIR`). Diretórios `0700`, arquivos `0600`, dono atual. Nada
dela é versionado: `.gitignore` e `.dockerignore` excluem `data/private/`, PDFs,
bancos SQLite e seus arquivos auxiliares.

```text
knowledge/
├── knowledge.sqlite3     # documentos, páginas extraídas, trechos, índice FTS5
├── documents/<id>.pdf    # cópia privada do PDF importado
├── work/                 # imagens temporárias do OCR (apagadas após cada página)
└── worker.lock           # impede dois processamentos simultâneos
```

## Importar um livro

A importação é feita pela linha de comando; a interface web não recebe uploads.

```sh
netatlas knowledge import LIVRO.pdf \
  --title "Redes de Computadores e a Internet: Uma Abordagem Top-Down" \
  --author "James F. Kurose" --author "Keith W. Ross" \
  --edition "6ª" --language pt-BR --category livro --priority 100 --process
```

- O arquivo original não é alterado: o importador grava uma cópia privada e
  calcula o SHA-256. O mesmo arquivo importado de novo é reconhecido.
- PDFs criptografados, arquivos sem cabeçalho `%PDF-` e arquivos acima de
  256 MiB são recusados.
- `--process` extrai página por página. `Ctrl-C` pausa depois da página atual;
  `netatlas knowledge process ID` retoma sem refazer páginas concluídas.

## Extração

1. `pdftotext` lê a camada de texto de cada página.
2. A camada é reprovada quando mais de 2% dos caracteres são glifos de uso
   privado ou U+FFFD (fontes sem tabela de caracteres) ou quando há menos de
   100 caracteres.
3. Páginas reprovadas passam por OCR local (`pdftoppm` → `tesseract -l por`),
   uma página e uma thread por vez, com prioridade baixa.
4. Cada página é gravada com método (`text`/`ocr`), estado e tempo. Esse
   registro serve como checkpoint.

Requisitos: `poppler-utils`. O OCR é opcional (`tesseract-ocr` e
`tesseract-ocr-por`); sem ele, as páginas reprovadas ficam marcadas como
“sem texto confiável” e o documento fica parcialmente indexado.

## Páginas impressas

O número físico (página do PDF) é sempre registrado. O número impresso vem do
cabeçalho da página:

- **verificada**: o número lido na própria página é confirmado por uma página
  vizinha (até 3 páginas de distância) com o mesmo deslocamento;
- **inferida**: a página fica entre duas verificadas com o mesmo deslocamento,
  a no máximo 20 páginas;
- caso contrário, **desconhecida**: apenas a página do PDF é mostrada.

Antes da confirmação, as leituras que quebram a ordem das páginas são
descartadas. O OCR pode errar o mesmo dígito em páginas seguidas, e uma
leitura errada confirmaria a outra. Uma leitura isolada também conta como
verificada quando concorda com as páginas verificadas dos dois lados.

A interface e a CLI sempre dizem se a página impressa é verificada ou inferida.

## Trechos

- O cabeçalho corrido é removido. A hifenização de fim de linha é desfeita
  quando a palavra unida existe no documento, e os hífens legítimos são
  mantidos (`peer-to-peer`, `Accept-Language`).
- Linhas de destroço do OCR (fórmulas e figuras ilegíveis) são descartadas e
  contadas. Nenhum texto é inventado para preencher falhas.
- Capítulo, seção e subseção vêm dos títulos numerados (`3.5.6 …`). O sumário
  e as referências cruzadas não reiniciam a estrutura.
- Os títulos de capítulo vêm do cabeçalho corrido do corpo, confirmado em
  pelo menos duas páginas; o sumário só preenche lacunas. A página de abertura
  de cada capítulo já pertence a esse capítulo.
- Índice remissivo e sumário recebem a marca `navigation`; referências
  bibliográficas, `bibliography`. Nenhum dos dois aparece nas pesquisas.
  Exercícios, problemas, Wireshark Labs e tarefas recebem `exercise`, e as
  entrevistas, `interview`; esses trechos continuam pesquisáveis, mas ficam
  abaixo do texto explicativo.
- Cada trecho tem cerca de 350 tokens (no máximo 600) e repete 60 tokens do
  trecho anterior.
- Os trechos recebem marcas de limitação: `figure`, `table`, `formula`,
  `unreadable` e `ocr`. O Atlas mostra essas limitações ao usuário.

## Fontes do NetAtlas

Artigos, protocolos, ajuda e glossário do projeto são indexados automaticamente
(`netatlas knowledge sync`, também executado quando a API inicia). Eles apontam
para as rotas internas e complementam o livro. Os candidatos são buscados
separadamente por origem e, enquanto houver trechos relevantes de livros
importados, o conteúdo do NetAtlas ocupa no máximo um terço dos resultados.

## Comandos

| Comando | Efeito |
| --- | --- |
| `knowledge list` | Lista documentos e estados. |
| `knowledge status ID` | Páginas por método e estado; páginas com problema. |
| `knowledge process ID` | Retoma a extração e indexa. |
| `knowledge reindex ID` | Recria os trechos a partir das páginas já extraídas (sem OCR). |
| `knowledge enable/disable ID` | Inclui ou exclui o documento das pesquisas. |
| `knowledge remove ID --yes` | Apaga a cópia privada, as páginas e os trechos. |
| `knowledge search "pergunta"` | Modo consulta pela CLI. |
| `knowledge check` | Verificação de integridade do FTS5. |
| `knowledge evaluate ID` | Avalia a recuperação contra o sumário do livro. |
| `knowledge structure ID` | Seções do corpo com páginas e inconsistências em relação ao sumário. |
