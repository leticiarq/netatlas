# NetAtlas

NetAtlas é uma plataforma open source para ajudar pequenas empresas, administradores de infraestrutura e profissionais de TI a compreender, diagnosticar e acompanhar redes sob sua responsabilidade. O projeto combina uma ferramenta prática com material que ensina os fundamentos de redes usados por ela.

O repositório implementa M00–M08: diagnósticos, descoberta, endereçamento e rotas,
protocolos, análise de pacotes, monitoramento, auditoria básica e backend REST
com persistência SQLite e dashboard React. O escopo e os limites estão no [roadmap](ROADMAP.md).

## Requisitos

- Linux como ambiente de desenvolvimento prioritário.
- Python 3.12 ou posterior dentro da série 3.x compatível com o projeto.
- `pip` ou [uv](https://docs.astral.sh/uv/) para instalar o pacote e as ferramentas de desenvolvimento.

## Instalar e executar

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[api,dev]'

netatlas --help
netatlas --version
netatlas interfaces
netatlas gateway
netatlas diagnostics --help
netatlas discovery --help
netatlas addressing subnet 192.0.2.130/25
netatlas addressing vlsm --network 192.0.2.0/24 --hosts 100 50 10
netatlas routing --help
netatlas protocols --help
netatlas diagnostics web --help
```

A instalação editável aponta o ambiente para `src/netatlas`, então mudanças no código ficam disponíveis sem reinstalar o pacote. Para usar uv, os comandos equivalentes são `uv venv` e `uv pip install -e '.[api,dev]'`.

## Verificações locais

```bash
pytest
ruff check .
ruff format --check .
pip-audit
```

O GitHub Actions executa os testes, lint, verificação de formatação, auditoria de dependências e detecção de segredos. Os resultados do ambiente local desta milestone estão registrados em [docs/development.md](docs/development.md).

## Escopo e segurança

O NetAtlas destina-se a redes próprias ou para as quais o operador recebeu autorização explícita. Comandos ativos exigem `--authorized`; testes automatizados não enviam tráfego. Consulte [diagnósticos](docs/network-diagnostics.md), [descoberta](docs/discovery.md), [endereçamento e rotas](docs/addressing-routing.md) e [protocolos](docs/protocols.md) para limites, metodologia e uso. Consulte [SECURITY.md](SECURITY.md) antes de relatar uma vulnerabilidade.

## Documentação

- [Requisitos e arquitetura](docs/architecture.md)
- [Diagnóstico de redes e fundamentos](docs/network-diagnostics.md)
- [Descoberta e inventário local](docs/discovery.md)
- [Endereçamento IP, planejamento e rotas](docs/addressing-routing.md)
- [Diagnóstico de protocolos e serviços](docs/protocols.md)
- [Desenvolvimento e validação](docs/development.md)
- [Atlas: arquitetura](docs/assistant/architecture.md), [base de conhecimento](docs/assistant/knowledge-base.md), [segurança](docs/assistant/security.md), [avaliação da recuperação](docs/assistant/retrieval-evaluation.md) e [avaliação das respostas](docs/assistant/answer-evaluation.md)
- [Roadmap](ROADMAP.md)
- [Como contribuir](CONTRIBUTING.md)
- [Instruções para agentes e contribuidores](AGENTS.md)

A M05 adiciona `netatlas packets interfaces`, `capture`, `analyze` e `statistics`.
Consulte [Packet Analysis](docs/packet-analysis.md) para análise PCAP, filtros,
JSON, limites e a captura restrita de SYN IPv4 sem payload.

A M06 adiciona `netatlas monitor run` e `netatlas monitor report`: ciclos
autorizados, histórico com retenção, estado Wi-Fi e auditoria básica de serviços.
Veja [monitoramento e segurança](docs/monitoring-security.md).


## Backend REST e SQLite — M07

Instale `python -m pip install -e '.[api,dev]'` e configure `NETATLAS_TOKEN`
antes de executar `netatlas-api` como usuário comum. O servidor usa
`127.0.0.1:8000`, token obrigatório e nenhuma rede autorizada por padrão.
OpenAPI em `/openapi.json` e Swagger em `/docs`.
Contratos, persistência, autorização e limites: [guia da API](docs/backend-api.md).


## Dashboard React — M08

Com Node 22.18+ e npm, execute `npm --prefix src/netatlas/web ci --no-audit --no-fund`
e `npm --prefix src/netatlas/web run build`. Inicie `netatlas-api` como usuário
comum e abra `http://127.0.0.1:8000/ui/`. Informe o token da API; ele fica apenas
na memória da aba. Instalação, telas, identidade visual, testes e limitações no
[guia do dashboard](docs/frontend-dashboard.md).


## Atlas — assistente de Redes de Computadores

O Atlas consulta uma base de conhecimento privada e local (livros importados
pela CLI e conteúdos do NetAtlas) e mostra referências verificáveis.

- **Atlas Conhecimento** (padrão; `#atlas`, `netatlas knowledge answer`): monta
  respostas com textos que já existem no NetAtlas — definição, funcionamento,
  comparação, diagrama, laboratório, ferramenta — e indica onde o assunto está
  no livro. Funciona offline, sem modelo de linguagem e sem Ollama.
- **Atlas IA** (opcional, desligado): interface para um provedor generativo.
  Nenhum vem configurado. A integração antiga com o Ollama local continua no
  código como experimental e só funciona com `NETATLAS_ATLAS_AI_ENABLED=true`.

A busca textual (SQLite FTS5) está sempre disponível. A busca semântica é um
extra opcional (`pip install -e '.[api,semantic]'`) com um modelo de embeddings
de 124 MB executado na CPU; ela só ordena trechos, não escreve texto. O NetAtlas
não baixa modelos: veja [como instalar](docs/assistant/knowledge-base.md#busca-semântica-opcional).

Medido em um notebook com 8 GB de RAM: API em repouso com 58 MiB, pico de
511 MiB na primeira pergunta semântica e resposta em ~0,2 s (~2,4 s quando o
modelo precisa ser carregado). Avaliação da
[recuperação](docs/assistant/retrieval-evaluation.md).

O Atlas explica e recomenda; não executa comandos nem operações de rede. Os
artigos e protocolos têm o botão "Perguntar ao Atlas", que o abre com a página
atual como contexto.

Importação de um PDF próprio: `netatlas knowledge import ARQUIVO.pdf --title …
--author … --process`. O PDF, o texto extraído e o índice ficam em
`~/.local/state/netatlas/knowledge` (permissões 0700/0600) e nunca devem ser
versionados. Detalhes em [docs/assistant](docs/assistant/architecture.md).
