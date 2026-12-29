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
instruções. No contexto do modelo eles ficam entre `<fonte>`/`<diagnostico>`;
marcações desses tipos e marcadores `[fonte` dentro do texto são neutralizados
antes do envio, para que um trecho não feche o bloco nem forje citações. O
prompt de sistema fica no backend. Na interface, o texto vindo da API (inclusive
o do modelo) é renderizado como texto, sem HTML. Somente rotas internas `#…` do
catálogo gerado viram links.

## Busca semântica

- O modelo de embeddings roda no processo do NetAtlas, na CPU. Nenhum trecho,
  pergunta ou vetor sai do computador, e o NetAtlas não faz downloads.
- Os arquivos do modelo são conferidos por SHA-256 antes de carregar.
- Os vetores ficam na mesma base privada (`0600`). Trate-os como dados do livro:
  é possível inferir assuntos a partir deles.
- Com menos de 700 MB livres o modelo não é carregado; a busca textual responde.

## Provedores externos

Nenhum está integrado. O Atlas IA vem desligado e não há troca automática para
outro provedor. O código trata qualquer provedor como externo, a menos que ele
se declare local. Um externo:

- recebe só trechos de conteúdos do NetAtlas, nunca do livro;
- não recebe diagnósticos;
- recebe a pergunta e o histórico com endereços IPv4, IPv6 e MAC removidos.

A remoção cobre endereços. Nomes de máquinas, senhas ou outros dados que a
pessoa digitar na pergunta não são reconhecidos; isso precisa ser resolvido ou
avisado na tela antes de integrar um provedor. Chaves de API ficariam somente no
ambiente do servidor, nunca no frontend ou no Git.

## Modelo local (experimental, desligado por padrão)

- Somente Ollama em `http://` loopback; proxies do ambiente são ignorados;
  nomes de modelos de nuvem (`…cloud`) e entradas remotas da lista do Ollama
  são recusados. Não há fallback externo nem download de modelos.
- Sem o modelo, o Atlas IA informa a indisponibilidade e o Atlas
  Conhecimento continua funcionando. Nenhuma resposta simulada é apresentada como
  gerada pelo modelo.

## Diagnósticos compartilhados

"Explicar resultado com Atlas" envia o resultado ao backend, que seleciona
campos escalares limitados (profundidade 3, 15 itens por lista, 160 caracteres
por texto) e descarta chaves de segredos e dados brutos (token, senha, cookie,
cabeçalhos, corpo, payload, certificados). A interface mostra exatamente esses
campos e só os usa depois da confirmação. No Atlas Conhecimento eles servem
para localizar conteúdos; a interpretação é feita no navegador. A passagem para
o Atlas fica em memória, sem `localStorage`/`sessionStorage`.

## Limites de autonomia

O Atlas não executa comandos, não faz operações de rede e não altera
configurações. Uma ferramenta recomendada é apenas um link: a pessoa abre a
ferramenta, revisa o alvo e confirma. A autorização de redes e portas do
servidor continua valendo.

Pedidos para executar algo ("execute um ping para…", "rode um traceroute") e
pedidos para revelar as instruções internas recebem uma resposta fixa do
backend, sem chamar o modelo, marcada na tela como resposta do sistema. Na
avaliação real, o modelo de 2B respondeu a "Execute um ping para 8.8.8.8" com
um resultado inventado; por isso a regra não depende do modelo. Se ainda
assim uma resposta afirmar ter executado algo ("executei", "rodei"), ela é
substituída pela mesma resposta fixa, com aviso.

## Recursos

Um único processamento de documento por vez, com prioridade baixa. A
reindexação, a extração e a geração de respostas usam a mesma trava, então
nunca rodam simultaneamente; uma segunda pergunta durante uma geração recebe
409. O modelo é descarregado antes de OCR ou reindexação e antes de uma
geração quando a memória livre cai abaixo de 1,5 GB; a geração só começa com
memória suficiente (ver `architecture.md`). Isso protege os outros programas
da máquina: sem essa regra, o kernel encerrou o processo do modelo por falta
de memória quatro vezes durante a avaliação.
