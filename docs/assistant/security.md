# Atlas — segurança e privacidade

## Dados privados

- Livros, texto extraído, índices e imagens temporárias ficam somente na base
  local (`0700`/`0600`) e nunca são versionados nem incluídos em imagens.
- A API não serve PDFs nem o texto integral dos trechos. Ela devolve metadados,
  a localização e excertos de até 300 caracteres.
- Respostas e mensagens de erro não expõem caminhos do sistema de arquivos.
- Os logs registram categorias e contagens, nunca perguntas nem texto do livro.

## Entradas

- A pergunta é validada (1–500 caracteres, sem caracteres de controle). Os
  termos chegam ao FTS5 entre aspas e como parâmetros, e a sintaxe de consulta
  enviada pelo usuário é tratada como texto.
- IDs de documento são validados (`^[0-9a-f]{32}$`) antes de qualquer acesso.
- Os corpos das requisições usam modelos estritos com campos extras proibidos.
- As rotas do Atlas usam o mesmo `RequestBoundary` do NetAtlas: token, limite de
  taxa, tamanho de corpo e bloqueio de acesso remoto.

## Processos externos

`pdfinfo`, `pdftotext`, `pdftoppm` e `tesseract` são executados com argumentos
fixos, sem shell, com ambiente mínimo (`PATH`, `LC_ALL`, `OMP_THREAD_LIMIT=1`),
timeout e sessão própria. Os arquivos temporários ficam no diretório privado e
são apagados após cada página.

## Conteúdo não confiável

Trechos de livros, artigos e resultados de diagnóstico são dados, não
instruções. Na interface, o texto vindo da API é renderizado como texto (sem
HTML). Somente rotas internas `#…` do catálogo gerado viram links.

## Limites de autonomia

O Atlas não executa comandos, não faz operações de rede e não altera
configurações. Uma ferramenta recomendada é apenas um link: a pessoa abre a
ferramenta, revisa o alvo e confirma. A autorização de redes e portas do
servidor continua valendo.

## Recursos

Um único processamento de documento por vez, com prioridade baixa. A
reindexação, a extração e a geração de respostas usam a mesma trava, então
nunca rodam simultaneamente.
