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
para as rotas internas e complementam o livro.

## Regra de seleção dos trechos (implementada em `retrieval.select`)

Os escores BM25 não são comparáveis entre fontes: textos do NetAtlas são curtos
e repetem o nome do assunto no título, então sempre pontuam mais que uma página
do livro. Por isso:

1. Os candidatos são buscados separadamente por origem (livros importados e
   NetAtlas), até 60 de cada.
2. Escore de cada trecho: BM25 (título com peso 3) × prioridade da fonte ×
   (1 + cobertura dos conceitos da pergunta) × 1,5 quando todos os conceitos
   aparecem juntos; exercícios e entrevistas × 0,4.
3. Com dois ou mais conceitos, trechos que cobrem menos da metade deles são
   descartados.
4. Relevância normalizada **dentro de cada origem**: escore ÷ melhor escore
   daquela origem. Abaixo de 0,25 o trecho é descartado.
5. Peso de origem: livro 1,0, NetAtlas 0,9. É uma preferência leve, não uma
   cota: o melhor trecho do NetAtlas fica à frente do segundo trecho do livro
   quando este é menos relevante que 90% do melhor do livro.
6. No máximo 2 trechos por documento do NetAtlas, deduplicação por semelhança
   (Jaccard > 0,8) e orçamento de tokens.

Não existe divisão fixa entre fontes. (A regra anterior, "no máximo um terço
das vagas para o NetAtlas enquanto houver trechos do livro", foi substituída;
ela permitia 3 trechos do NetAtlas quando o livro tinha poucos trechos
relevantes, como na pergunta sobre CIDR.)

## Busca semântica (opcional)

Requer o extra `semantic` (NumPy, ONNX Runtime e tokenizers; ~154 MB em disco,
sem PyTorch) e um processador x86-64 com AVX2. O NetAtlas não baixa o modelo.
Para instalá-lo, sempre desta revisão:

```sh
pip install -e '.[api,semantic]'
DIR=~/.local/state/netatlas/knowledge/models/granite-embedding-97m-multilingual-r2
URL=https://huggingface.co/ibm-granite/granite-embedding-97m-multilingual-r2/resolve/d0638e6c9b1f30388df3fd3187951b547c422883
mkdir -p -m 700 "$DIR"
curl -fL -o "$DIR/model_quint8_avx2.onnx" "$URL/onnx/model_quint8_avx2.onnx"
curl -fL -o "$DIR/tokenizer.json" "$URL/tokenizer.json"
netatlas knowledge embed
```

São 124 MB, licença Apache-2.0. O SHA-256 dos dois arquivos é conferido ao
carregar; um arquivo diferente é recusado.

- `embed` processa um trecho por vez e grava a cada 16. `Ctrl-C` interrompe e a
  próxima execução continua de onde parou.
- Cada vetor é identificado pelo conteúdo do trecho. Só textos novos ou
  alterados são processados, e reindexar um documento igual não custa nada.
- Índice remissivo, sumário e bibliografia não recebem vetor.
- Remover um documento apaga também os seus vetores.
- A tabela `embeddings` é criada ao abrir a base, sem alterar as existentes.

Medido em 29/12/2026 (i5-1235U, 2.746 trechos, com outros programas abertos):
10 min 8 s, pico de 407 MB no processo e +4,4 MB na base.

## Comandos

| Comando | Efeito |
| --- | --- |
| `knowledge list` | Lista documentos e estados. |
| `knowledge status ID` | Páginas por método e estado; páginas com problema. |
| `knowledge process ID` | Retoma a extração e indexa. |
| `knowledge reindex ID` | Recria os trechos a partir das páginas já extraídas (sem OCR). |
| `knowledge enable/disable ID` | Inclui ou exclui o documento das pesquisas. |
| `knowledge remove ID --yes` | Apaga a cópia privada, as páginas e os trechos. |
| `knowledge answer "pergunta"` | Resposta estruturada do Atlas Conhecimento. |
| `knowledge search "pergunta"` | Só a busca textual. |
| `knowledge embed` | Gera os vetores que faltam para a busca semântica. |
| `knowledge check` | Verificação de integridade do FTS5. |
| `knowledge evaluate ID` | Avalia a recuperação contra o sumário do livro. |
| `knowledge structure ID` | Seções do corpo com páginas e inconsistências em relação ao sumário. |
| `knowledge ask "pergunta" [--then "acompanhamento"]` | Atlas IA experimental pela CLI (Ollama local). |
| `knowledge evaluate ID --modes` | Compara as buscas textual, semântica e híbrida. |
| `knowledge evaluate ID --rewrite` | Compara a busca textual com a busca com reformulação pelo modelo local. |
