# Desenvolvimento e validação

## Instalação editável

Com Python 3.12:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

O extra `dev` mantém pytest, Ruff e pip-audit fora das dependências de runtime. As faixas compatíveis ficam no `pyproject.toml`; não existe lockfile na M00, portanto a resolução pode avançar dentro dessas faixas. Um lock pode ser adicionado quando o fluxo de release e a matriz de ambientes forem definidos.

## Executar

```bash
netatlas --help
netatlas --version
netatlas interfaces
netatlas gateway
netatlas diagnostics --help
```

`argparse` apresenta erro e uso para opções inválidas. Sem subcomando, a CLI mostra ajuda e termina com status 0. Consulte [network-diagnostics.md](network-diagnostics.md) para os comandos ativos da M01.

## Checks

```bash
pytest
ruff check .
ruff format --check .
pip-audit
```

O workflow `.github/workflows/ci.yml` roda os mesmos checks em Python 3.12 e Gitleaks para detecção de segredos. A auditoria depende do serviço de advisories do PyPI.

## Execução nesta M00

Ambiente observado: Python 3.12.3. Inicialmente o acesso ao PyPI falhou por resolução de DNS. Depois de liberar a instalação, foi criado um venv isolado e instalado `.[dev]`. A primeira auditoria usou por engano um venv que herdava os pacotes do sistema e relatou 327 achados em pacotes alheios ao projeto. A auditoria final foi executada no venv isolado; apontou pip 24.0 e pytest 8.4.2 vulneráveis. O pip foi atualizado a 26.3.1 e a faixa de pytest no projeto foi elevada para `>=9.0.3,<10` (resolvida para 9.2.0 neste ambiente).

Resultados observados nesta revisão:

| Check | Resultado |
| --- | --- |
| Instalação editável do pacote com o extra `dev` | passou em venv isolado |
| `netatlas --help` e `netatlas --version` | passaram; versão `0.1.0` |
| `pytest -q` | passou: 2 testes |
| `ruff check .` | passou |
| `ruff format --check .` | passou: 12 arquivos já formatados |
| `pip-audit` | passou: nenhum advisory conhecido nas dependências do venv; o próprio pacote local não existe no PyPI e foi listado como ignorado pelo auditor |
| Gitleaks | não executado localmente: CLI ausente; workflow configurado para GitHub Actions, ainda sem execução remota nesta milestone |
| `git diff --check` | passou |

O resultado do Gitleaks ainda depende da primeira execução do workflow no GitHub. O lock de versões resolvidas não foi introduzido nesta milestone; as dependências usam faixas delimitadas no `pyproject.toml`.

## Execução nesta M01

Os testes unitários e de integração da CLI substituíram processos externos por
fixtures e não enviaram tráfego. A inspeção local confirmou os nomes das
interfaces de `list_interfaces()` contra `/sys/class/net` e executou o fallback
de rotas via `/proc/net`. `ip -j address show` não pôde ser comparado: embora `ip`
esteja instalado, o sandbox negou abertura de socket netlink. A tentativa de
consulta local com `ethtool` também falhou no ambiente. `iperf3` não está
instalado; seu JSON e erros foram verificados com fixtures. `ping` está instalado,
mas não foi executado: os checks do repositório não podem enviar tráfego.

| Check | Resultado observado |
| --- | --- |
| `pytest -q` | 17 testes passaram |
| `ruff check .` | passou |
| `ruff format --check .` | passou, 17 arquivos formatados |
| `git diff --check` | passou |
| CLI local `interfaces`, `gateway` e `rates --duration 0.2` | JSON válido; sem tráfego ativo |
| `python labs/signals.py` | executou com dados sintéticos |
| Busca estática por padrões de credenciais em código, testes e docs | nenhuma ocorrência |
| `pip-audit` e Gitleaks nesta M01 | não executados: o primeiro requer acesso de rede, proibido para checks; o segundo não está instalado |

A comparação numérica de RTT com `ping`, de velocidade com `ethtool` e de taxa
fim a fim com `iperf3` ainda depende de um ambiente autorizado com acesso às
ferramentas e à rede. As instruções de conferência estão no guia de diagnóstico.
