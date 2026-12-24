# Desenvolvimento e validação

## Instalação editável

Com Python 3.12:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[api,dev]'
```

O extra `dev` mantém pytest, Ruff e pip-audit fora das dependências de runtime. As faixas compatíveis ficam no `pyproject.toml`; não existe lockfile na M00, portanto a resolução pode avançar dentro dessas faixas. Um lock pode ser adicionado quando o fluxo de release e a matriz de ambientes forem definidos.

## Executar

```bash
netatlas --help
netatlas --version
netatlas interfaces
netatlas gateway
netatlas diagnostics --help
netatlas discovery --help
netatlas addressing --help
netatlas routing --help
netatlas protocols --help
netatlas diagnostics web --help
netatlas monitor --help
```

`argparse` apresenta erro e uso para opções inválidas. Sem subcomando, a CLI mostra ajuda e termina com status 0. Consulte [network-diagnostics.md](network-diagnostics.md), [discovery.md](discovery.md), [addressing-routing.md](addressing-routing.md) e [protocols.md](protocols.md) para M01 a M04, respectivamente.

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

## Execução nesta M02

Os testes de descoberta usam tabelas, respostas ARP/NDP e inventários sintéticos.
Nenhum alvo foi sondado. O sandbox bloqueia netlink, impedindo uma comparação
direta com `ip neigh`; o parser de `/proc/net/arp` foi testado com fixture.
`arping` e `ndisc6` não estão instalados. `tcpdump` está disponível, mas não foi
executado sem rede de laboratório autorizada. O guia de descoberta descreve
como comparar resultados e capturas nesse ambiente.

| Check | Resultado observado |
| --- | --- |
| `pytest -q` | 29 testes passaram, incluindo regressão M00/M01 |
| `ruff check .` | passou |
| `ruff format --check .` | passou, 22 arquivos formatados |
| `git diff --check` | passou |
| `python labs/switch_crc.py` | passou; simulação sem rede |
| CLI `discovery devices --cached` com arquivo temporário | passou; JSON vazio sem rede |
| Busca estática de padrões de credenciais | nenhuma ocorrência |
| `pip-audit`, Gitleaks e Bandit | não executados: auditoria exige rede, proibida para checks; Gitleaks e Bandit ausentes |

Os testes não substituem a conferência em um enlace próprio com `ip neigh` e
captura controlada de ARP/NDP. A varredura ativa depende das permissões do
utilitário do sistema e não garante cobertura completa dos dispositivos.

## Execução nesta M03

Ambiente: Python 3.12.3. Os cálculos foram comparados com a biblioteca
`ipaddress`; os testes cobrem `/0`, `/31`, `/32`, `/64`, `/127`, `/128`, máscaras
inválidas, conversões binárias, classificação, agregação, sobreposição, VLSM
IPv4/IPv6 e esgotamento do pool. Não enumeram redes grandes. Os testes da CLI
e dos processos usam respostas sintéticas, inclusive asteriscos, múltiplos
endereços por salto, anotações ICMP e caminhos incompletos.

`ip` está disponível, mas as tentativas locais de leitura de tabelas e de
`route get` foram bloqueadas por netlink no sandbox. `traceroute` não está
instalado e não foi feita sondagem real. A comparação com as ferramentas nesses
casos é de comandos e respostas documentais por fixtures; a comparação real
de tabelas, caminho e RTT ainda depende de ambiente autorizado e permissões.

| Check | Resultado observado |
| --- | --- |
| `pytest -q` | 86 testes passaram, incluindo regressão M00/M01/M02 |
| `ruff check .` | passou |
| `ruff format --check .` | passou, 29 arquivos formatados |
| `git diff --check` | passou |
| `python labs/routing_algorithms.py` | Dijkstra e Bellman-Ford: custo A→C = 3; AND IPv4: `192.0.2.128` |
| `routing table`/`routing get` locais | bloqueados por netlink; sem tráfego ou dados reais publicados |
| Traceroute real | não executado: utilitário ausente; checks não podem sondar a rede |

A autorrevisão conferiu tratamento de `/31` e `/127`, ausência de broadcast
IPv6, validação antes de executar processos e limites de memória/saída de
CIDR/VLSM. Traceroute usa argumentos em lista, sem shell ou DNS, autorização
explícita, frequência limitada e timeout por sonda e processo. Os testes de
parâmetros inválidos confirmam que o processo não é iniciado.

Gitleaks e Bandit não estão disponíveis localmente. `pip-audit` não foi
executado nesta etapa porque depende de rede, proibida nos checks. A busca
estática por padrões de credenciais encontrou apenas variáveis `token`/`tokens`
do parser de traceroute, sem credenciais identificadas. Essa busca não substitui
um scanner de segredos nem uma auditoria de vulnerabilidades.

## Execução nesta M04

Ambiente: Python 3.12.3 com dnspython 2.9.2. A instalação dessa dependência
foi necessária para DNS; os checks não consultaram rede. O fixture autouse
em `tests/conftest.py` impede abertura de sockets e resolução real do sistema,
exigindo mocks explícitos. Os testes cobrem os cinco registros DNS, fallback
TCP de DNS truncado, NXDOMAIN/SERVFAIL/REFUSED, timeout, limites de saída,
resposta UDP correlacionada e silêncio inconclusivo, TCP recusado/timeout,
validação TLS padrão, hostname, expiração, HTTP fragmentado/chunked,
redirecionamento não seguido, cabeçalhos grandes, corpo incompleto e prazo total.

| Check | Resultado observado |
| --- | --- |
| `pytest -q` | 158 testes passaram, incluindo regressão M00–M03 e integração da CLI |
| `ruff check .` | passou |
| `ruff format --check .` | passou, 37 arquivos formatados |
| `git diff --check` | passou |
| Ruff `--select S` nos três módulos M04 e no lab de sockets | passou |
| Ruff `--select S` em `src/netatlas` e `labs` completos | dois achados anteriores à M04, revisados abaixo |
| `python -m pip check` | nenhuma dependência quebrada |
| Contexto TLS padrão | `check_hostname=True`, `verify_mode=CERT_REQUIRED` |
| Demonstração offline do handshake | PCAP sintético decodificado por `tcpdump -r`, sem sockets de rede |

A análise de segurança completa sinalizou S603 em `interfaces._run`, que
executa listas de argumentos sem shell e com timeout. As chamadas novas de
ping usam IP validado e contagem fixa; os outros chamadores existentes têm
validação própria. S105 em `routing.parse_trace` corresponde ao nome da
variável `token`, comparada com `*`, sem credencial. Não foram suprimidas
essas regras globalmente. Gitleaks e Bandit continuam ausentes. `pip-audit`
não foi executado porque consulta rede, proibida nos checks; `pip check`
verifica consistência de instalação, não advisories de segurança.

A autorrevisão verificou autorização antes de tráfego, IP fixado após DNS,
hostname original preservado no TLS, ausência de contexto TLS inseguro,
fechamento dos sockets também em erro, ausência de redirect/proxy automático
e limites cumulativos de tempo e bytes. A leitura de corpo HTTP que falha
depois dos cabeçalhos preserva o código HTTP já observado.

Os servidores TCP/UDP do laboratório e a captura de uma sessão real não foram
executados como checks. A demonstração de PCAP é sintética e não comprova
handshake real, certificado real ou interoperabilidade DNS/HTTP/TLS. O guia
M04 descreve como executar esses experimentos em loopback e observar uma
captura própria. Nenhum PCAP real, dado de rede ou credencial foi adicionado.

## Execução nesta M05

Os testes usam frames e PCAPs sintéticos, sem dados privados nem sockets reais.
Foram adicionados testes de endian, resolução temporal, cabeçalhos Ethernet,
ARP, IPv4/IPv6, ICMP, TCP, UDP e DNS, filtros, fluxos bidirecionais, JSON sem
payload, fragmentação, registros inválidos, arquivos não regulares, tamanho
máximo, limite de contagem, autorização e encerramento do helper por timeout.
A captura é simulada por processo substituto; nenhuma interface foi capturada.

Resultados reais: `pytest -q`: 175 passaram, incluindo regressão M00–M04;
`python -m pip check`: nenhuma dependência quebrada; `git diff --check`: passou.
O PCAP gerado por `labs/packet_headers.py` foi lido por `tcpdump -nn -vvv -r`
e pela CLI: ambos indicaram 192.0.2.1:12345 → 192.0.2.2:80, SYN, sequência 1,
janela 1024, TTL 64 e comprimento IP 40; tcpdump confirmou checksum TCP correto
e payload de tamanho zero. NetAtlas informou frame de 54 bytes.

Wireshark/tshark, Bandit e Gitleaks estão ausentes; comparação com Wireshark
não executada, com procedimento manual em `packet-analysis.md`. `pip-audit`
não foi executado por exigir rede, vedada nos checks. `pip check` não verifica
vulnerabilidades conhecidas. Ruff com regras S nos arquivos novos identificou
S603 em `subprocess.Popen`: revisão confirmou argumentos em lista, sem shell,
interface pertencente à lista local, contagem validada e filtro fixo. O helper
precisa ser instalado e autorizado pelo administrador; não há configuração de
privilégios automática. Captura real e interoperabilidade com outros formatos
não foram validadas. Limitações da captura restrita estão explicitadas no guia.

Checks finais M05: `ruff check .` passou; `ruff format --check .` passou
(41 arquivos); filtro BPF fixo compilado offline com `tcpdump -r ... -d`,
sem acesso a interfaces.

## Execução nesta M06

Foram revisados os contratos dos módulos existentes, a cobertura e documentação
M00–M05 e os registros de revisão dos PRs 1–9. As consultas ao GitHub não
retornaram comentários de conversa, comentários inline ou corpos de revisão.
A autoria e a publicação de PR não fazem parte desta implementação.

A configuração, as sondas, a coleta passiva, os relógios, as esperas e o estado
Wi-Fi foram exercitados com dados sintéticos. Nenhum destino ou interface real
foi sondado/capturado; os testes mantêm a proibição de sockets e resolução real.
O laboratório `network_controls.py` e a ajuda `monitor`/`monitor run` foram
executados offline. O exemplo JSON documental foi validado pelo parser em teste.

| Check | Resultado real |
| --- | --- |
| `pytest -q` | 234 testes passaram, incluindo regressão M00–M05 e integração CLI M06 |
| `ruff check .` | passou |
| `ruff format --check .` | passou: 50 arquivos |
| Ruff `--select S` nos módulos novos M06 e no laboratório | passou |
| Ruff `--select S` em `src/netatlas` e `labs` completos | três achados anteriores à M06, descritos abaixo |
| `python -m pip check` | nenhuma dependência quebrada |
| `git diff --check` | passou |
| Laboratório offline VLAN/PAT/acesso/QoS | destinatário da mesma VLAN, portas PAT distintas e 12 unidades atendidas sem perda/duplicação |

A autorrevisão conferiu validação antes de tráfego, escopo por host/porta e
interface, ausência de scan Wi-Fi e de payload/identificadores desnecessários,
TCP sem dados de aplicação, TLS padrão validado e estados inconclusivos sem
inferência de ataque. Conferiu confirmação de abertura/recuperação, deduplicação
de eventos, baseline relativa de RTT, política de serviço fechado e validade
TLS. A regra require_tls para sonda TCP sinaliza falta de verificação TLS na
configuração, não uma prova de serviço em texto claro.

Os testes também cobrem cadência persistente após reinício, exclusão de execução
concorrente, leitura de relatório durante lock, Ctrl+C/SIGTERM e Event, parada
antes do próximo serviço, descarte de mudanças interrompidas antes do commit,
falha de escrita preservando o histórico, rejeição de JSON/estado aninhado
inválido, symlink/FIFO/permissões inadequadas e retenção por idade, quantidade e
bytes. Não há validação de interoperabilidade com equipamento Wi-Fi real,
serviço TLS real ou disponibilidade sustentada: as integrações de medição foram
substituídas por fixtures. `iw` está ausente e `wpa_cli` está disponível, mas não
foi executado contra uma interface real. Fallback, desconexão e indisponibilidade
foram testados por fixtures.

Os três achados da varredura de segurança completa são S603 em
`interfaces._run` e no helper de captura M05 (argumentos em lista, sem shell,
com validação pelos chamadores) e S105 no nome `token` do parser de traceroute,
sem senha. Nenhuma regra foi suprimida globalmente. Bandit/Gitleaks não estão
instalados. `pip-audit` não foi executado porque usa rede, proibida para checks;
`pip check` só verifica consistência. As consultas de revisão de PR são leitura
do processo de desenvolvimento, não testes de rede do produto. Os limites
operacionais e de retenção estão em [monitoring-security.md](monitoring-security.md).

## Execução nesta M07 — Backend & Persistence

Lidos AGENTS.md, roadmap, arquitetura, módulos M01–M06, testes, guias e registros
anteriores de revisão. A leitura dos comentários dos PRs 1–9 pelo conector
GitHub retornou listas vazias. Alterações anteriores já presentes no workspace
foram preservadas. A M07 foi autorizada explicitamente nesta etapa 08.

Instalado o extra opcional API com FastAPI 0.168.4, Pydantic 2.14.4 e Uvicorn
0.58.0, além de httpx 0.29.0 no extra de desenvolvimento. A tentativa offline
sem isolamento de build falhou porque setuptools não estava no venv; a
instalação editável normal com isolamento de build passou e registrou
`netatlas-api`. Instalação de dependências e consultas documentais/de revisão
são preparação do desenvolvimento; os checks do produto não sondaram a rede.

| Check | Resultado observado |
| --- | --- |
| `pytest -q` | 295 testes passaram; 61 novos testes M07 e regressão dos 234 existentes. |
| `ruff check .` | Passou. |
| `ruff format --check .` | Passou, 57 arquivos. |
| `git diff --check` | Passou. |
| `python -m pip check` | Nenhuma dependência quebrada. |
| Instalação `.[api,dev]` | Passou; entrypoint netatlas-api registrado. |
| OpenAPI gerado em processo | 18 caminhos, schemas de entrada/saída e HTTPBearer presentes. |
| Runner com Uvicorn substituído | Bind 127.0.0.1, um worker, sem access log, sem proxy headers. Nenhum socket INET aberto. |
| CLI `--help` e `--version` | Passaram; versão 0.1.0. |
| Ruff `--select S` em src/netatlas e labs | 10 achados revisados: sete novos S608 e os três anteriores da M06. |

Starlette emitiu um aviso de depreciação de seu TestClient com httpx, recomendando
httpx2 para uma migração futura. Os testes passaram; nenhuma regra de warnings
foi suprimida. O runtime da API não usa httpx.

A autorrevisão dos sete S608 confirmou identificadores SQL provenientes somente
de `TABLES` (allowlist fixa) ou da tupla literal das projeções do monitor. Dados,
chaves, limites e offsets usam parâmetros SQLite. A entrada HTTP não seleciona
identificadores SQL; testes cobrem rejeição de nome de tabela malicioso e chave
com SQL tratado como dado. Não houve supressão global ou local da regra. Os três
achados anteriores são S603 nos helpers de subprocessos M01/M05, com listas de
argumentos e validação, e S105 na variável `token` do parser de traceroute.

Conferidos token obrigatório antes de ler corpos, bind/acesso remoto explícito,
CORS exato, rejeição de destinos não autorizados e nomes DNS, IPv4 mapeado,
metadata link-local, campos/argumentos/caminhos arbitrários, limites de bytes e
chunks, capacidade global e conflito de operações. Testes simulam falha de
rede, timeout, indisponibilidade SQLite e erro inesperado; textos sensíveis de
exceções não chegam ao corpo ou logger de tracebacks do servidor.

Persistência exercitada com transações reais em diretórios temporários privados:
rollback de todas as projeções, restauração do inventário e do monitor após
reinício, cadência após falha de coleta, retenção por linhas e bytes, limites de
registros, integridade SQLite, conexões fechadas também em erro, rejeição de
symlink/diretório público e schema futuro sem downgrade. Verificados alerta e
evento gerados pelo próprio motor M06, sem duplicar suas regras. Leituras
históricas continuam possíveis durante uma sonda simulada. Root e segunda
instância sobre o mesmo diretório foram recusados em testes.

Bandit/Gitleaks não estão instalados. `pip-audit` não foi executado porque exige
rede, proibida nos checks do repositório; `pip check` não verifica advisories.
Auditoria de dependências e Gitleaks continuam configurados no CI. Não foi
iniciado servidor real, enviado ICMP/UDP/TCP de diagnóstico, capturada interface
ou validado TLS de um proxy/equipamento real. Testes ASGI permitem exclusivamente
socketpair AF_UNIX para o event loop e mantêm INET/resolução real bloqueados.
Limitações de implantação, dados sensíveis, retenção sem daemon e possível
repetição de uma sonda após falha de persistência estão em
[backend-api.md](backend-api.md).

### Revisão complementar da M07

O workspace já continha os adaptadores M07 e 295 testes aprovados. A revisão
preservou as alterações existentes e confirmou novamente listas vazias nos
comentários dos PRs 1–9. Foram corrigidas três fronteiras do backend:

- Traceroute exige autorização de todas as portas UDP de 33434 até
  `33434 + max_hops`, inclusive, antes de chamar o motor M03. O timeout de
  0,5–3 s também consta no schema OpenAPI; seu padrão é 1 s.
- Preflights CORS continuam sem Bearer, mas passam pelos limites globais de
  frequência, tamanho, tempo e capacidade, além da política de clientes locais.
  Rejeições usam o envelope JSON; origens explicitamente permitidas conseguem
  ler também os erros de autenticação e admissão.
- `subprocess.TimeoutExpired`, inclusive como causa de `DiagnosticsError`, é
  traduzido para 504 sem expor comando, destino ou stderr.

Os 21 testes adicionais cobrem essas correções, autenticação antes de receber
o corpo, tentativa de contornar acesso remoto por X-Forwarded-For, revalidação
do escopo salvo após reinício, opções seguras do runner e recuperação após um
lock SQLite exclusivo real. Também verificam rejeição de FIFO, hardlink,
arquivo público, diretório no lugar do banco e symlink do diretório de estado.
Não foi alterada nenhuma regra de diagnóstico, inventário ou alerta do motor.

| Check final | Resultado observado nesta revisão |
| --- | --- |
| `pytest -q` | 316 passaram em Python 3.12.3, incluindo regressão M00–M07. |
| `ruff check .` | Passou. |
| `ruff format --check .` | Passou, 57 arquivos. |
| `git diff --check` | Passou. |
| `python -m pip check` | Nenhuma dependência quebrada. |
| Ruff `--select S` em `src/netatlas` e `labs` | Os mesmos dez achados descritos acima: sete S608, dois S603 e um S105; revisados, sem supressão. |
| Busca estática de padrões de segredos | Sem correspondências para chaves privadas e padrões AWS, GitHub e OpenAI; não substitui Gitleaks. |
| CLI `--help` e `--version` | Passaram, versão 0.1.0. |

Permanece um aviso de depreciação do TestClient Starlette com httpx. Bandit e
Gitleaks continuam ausentes. `pip-audit` não foi executado porque consulta a
rede; os checks locais respeitaram a proibição de operações de rede. Não foram
validados tráfego real, implantação pública ou TLS do proxy. A autorrevisão
conferiu a ordem dos middlewares, ausência de acesso privado no preflight,
autorização antes de subprocessos, erros sanitizados e rollback/retomada do
SQLite; os limites operacionais continuam documentados no guia da API.

## Execução nesta M08 — Frontend & Dashboard

Lidos AGENTS.md, arquitetura, contratos REST, módulos e testes M01–M07 e os
registros de autorrevisão anteriores. Consultas de leitura aos comentários inline
do PR #10 e às revisões/comentários do PR #12 retornaram listas vazias. O escopo
M08 foi autorizado explicitamente como etapa 09; o workspace anterior foi
preservado, sem publicação de outro PR nesta implementação.

O produto React fica em `src/netatlas/web`, com testes em `tests/frontend`.
Dependências runtime diretas do bundle: React e React DOM 19.3.1. Preparadas as
ferramentas Vite 8.4.5, ESLint 10.17.0, Prettier 3.10.3, Playwright 1.66.1 e
axe-core 4.14.1; o lockfile registra versões, origens e integridade. O Node 20
original não atende todas as dependências das ferramentas atuais. Os checks
finais usaram Node 22.24.0 preparado em `/tmp`, sem substituir o Node do sistema.
A documentação requer Node 22.18+. O runtime Python não depende de Node.

A preparação de dependências e a leitura das revisões não foram checks do
produto. Durante testes, cada requisição e cada asset do Chromium foi
interceptado e encaminhado por stdio ao TestClient ASGI, com SQLite temporário,
CSP real, sockets INET e resolução do backend bloqueados. Chromium usou um
executável já instalado e resolução desabilitada; recursos externos foram
abortados. Não foi iniciado servidor HTTP ou executada sonda/captura real.
Fixtures preenchidas existem apenas nos testes, substituindo as medições;
alertas, relatórios e persistência são produzidos pelo motor real.

| Check final | Resultado observado |
| --- | --- |
| `pytest -q` | 330 passaram em Python 3.12.3; 14 regressões/adaptadores M08 além dos 316 anteriores. |
| `ruff check .` | Passou. |
| `ruff format --check .` | Passou, 59 arquivos. |
| `git diff --check` | Passou. |
| `python -m pip check` | Nenhuma dependência quebrada. |
| Frontend `npm run lint` | Passou, ESLint e regras de hooks. |
| Frontend `npm run format:check` | Passou, fontes/configurações e testes mjs. |
| Frontend `npm test` | 9 testes passaram: cliente, precisão IPv6, falhas/timeouts, origem/credenciais e invariantes de segurança. |
| Frontend `npm run build` | Passou; JS 261,73 kB (81,70 kB gzip), CSS 12,19 kB (3,60 kB gzip), sem sourcemaps. |
| Frontend `npm run test:e2e` | 11 fluxos passaram em Chromium, sobre a API/SQLite reais em processo. |
| Axe WCAG A/AA/2.1 AA | Nenhuma violação nos estados exercitados das oito telas, relatório preenchido e largura móvel de 390 px. |
| `npm ls --omit=optional` | Árvore consistente com o lockfile. |
| Ruff `--select S` em `src/netatlas` e `labs` | Os mesmos dez achados da M07, revisados: sete SQL com allowlists, dois helpers de subprocesso e um nome de variável sem senha. |
| Busca estática de padrões de segredos | Sem correspondências para padrões de chave privada, AWS, GitHub ou OpenAI. |

Os fluxos do navegador incluem autenticação e saída, navegação pelas oito telas,
estados vazios, IPv4 e IPv6 com inteiro de 128 bits preservado, CIDR/VLSM,
histórico paginado, upload de PCAP vazio e SYN sintético, filtros por protocolo,
IP e porta, inspeção de cabeçalhos, recusa de destinos fora do escopo, configuração
inicial, ciclo do monitor e atualização das métricas, eventos de novos
dispositivos, política de serviço fechado, alertas de latência/expiração, TLS,
resposta 429 com atualização manual, expiração 401 e texto malicioso escapado.
Teclado móvel (Enter/Tab), foco no conteúdo, ausência de overflow da página e
limpeza da sessão ao recarregar também foram verificados.

A autorrevisão corrigiu rótulos de selects que incorporavam o texto das opções,
foco do menu móvel, avisos duplicados de erro, resultado anterior exibido ao
trocar uma operação, timestamp zero e atualização do histórico após um ciclo.
Demandas VLSM em texto decimal evitam arredondamento de inteiros grandes no
navegador. A CSP foi limitada ao bundle web para preservar o Swagger M07.

O teste de um PCAP com fluxo TCP revelou uma falha anterior do adaptador:
endpoints em tuplas eram aceitos pelo JSON da CLI/SQLite, mas rejeitados pelo
schema `JsonValue`, produzindo 422 depois de persistir uma análise válida.
`Backend.execute` agora normaliza pelo mesmo formato JSON e valida o envelope
antes do commit. O teste de regressão confirma resposta e histórico idênticos,
sem alterar o parser ou recalcular estatísticas no frontend.

Conferidos token apenas em memória, ausência de armazenamento/cookies/URLs de
credenciais, requests da mesma origem sem redirect, escape React de inventário
e evidências, CSP, campos de configuração sem segredos, limites de upload,
consentimento antes de sondas, ausência de polling ou retry de POST e captura
privilegiada indisponível. As tabelas preservam valores desconhecidos, lacunas,
denominadores e hipóteses do motor, sem usar zero ou dados fictícios como
fallback. Os controles de rede e retenção SQLite permanecem somente leitura.

Permanece o aviso de depreciação Starlette TestClient/httpx. O runner de navegador
também informou conflito entre NO_COLOR e FORCE_COLOR, sem falha de teste.
`npm audit` e `pip-audit` não foram executados porque consultam rede, proibida
nos checks locais; integridade do lockfile não verifica advisories. Bandit e
Gitleaks não foram usados localmente. A execução do novo job frontend no CI
remoto ainda não foi observada. Interoperabilidade de equipamentos, tráfego
real, proxy TLS, leitores de tela reais e outros navegadores não foram validados.
A checagem axe não é certificação integral de acessibilidade. Instalação, uso e
limitações estão em [frontend-dashboard.md](frontend-dashboard.md).

## Execução — Redesign do frontend

Lidos AGENTS.md, README, roadmap, guias M07/M08, o código React e os testes do
navegador. O redesign altera apresentação, navegação e testes; contratos da API,
regras de negócio e o backend Python não mudaram. A única mudança fora de
`src/netatlas/web` é a ponte de testes `tests/frontend/api_bridge.py`, que passou
a transportar corpos em base64: antes, fontes e imagens chegavam corrompidas ao
Chromium nos testes.

Preparação (não é check): `npm install --save-dev @fontsource-variable/dm-sans`
com Node 22.24.0, única dependência nova, de build. As dependências de produção
continuam React e React DOM. Os assets da marca foram gerados a partir do arquivo
oficial da logo no Chromium do Playwright, sem bibliotecas novas.

| Check | Resultado observado |
| --- | --- |
| `pytest -q` | 330 passaram. |
| `ruff check .` / `ruff format --check .` | Passaram; 59 arquivos formatados. |
| `git diff --check` | Passou. |
| Frontend `npm run lint` / `format:check` | Passaram. |
| Frontend `npm run build` | Passou; JS 278,75 kB (86,92 kB gzip), CSS 17,24 kB (4,70 kB gzip), fontes DM Sans 55 kB, sem URLs externas no HTML. |
| Frontend `npm test` | 10 passaram (inclui formatação de taxa e tempo relativo). |
| Frontend `npm run test:e2e` | 11 fluxos passaram; axe sem violações nas 14 telas, favicon/ícones servidos e decodificados, título por tela. |

Screenshots reais em 1920×1080, 1366×768, 1024×768, 768×1024 e 390×844, com a
ponte ASGI e fixtures sintéticas (sem servidor HTTP nem sondas), estão em
[screenshots/frontend-redesign](screenshots/frontend-redesign/). Nenhuma tela
apresentou rolagem horizontal da página; tabelas largas rolam dentro do próprio
contêiner. Não foram validados outros navegadores, leitor de tela real nem a
barra de abas de um navegador com interface (o Chromium de teste é headless).

## Execução — Área educacional interativa

Lidos AGENTS.md, ROADMAP, a especificação da área educacional, o frontend
existente e os testes. A área é exclusivamente de frontend: não há endpoint
novo nem dependência nova. A mudança de backend nesta branch é anterior e
separada: a seleção de tipos de registro DNS no diagnóstico de protocolos, com
teste em `tests/test_api.py`. Detalhes de conteúdo, formato, segurança e
verificação de referências estão em [educational-area.md](educational-area.md).

Baseline, medida antes da implementação:

- `pytest`: 330 passaram.
- `ruff`: passou.
- Frontend `npm test`: 10 passaram.
- E2E: 11 fluxos, registrados no redesign.

Checks finais, com Node 22.24.0:

| Check | Resultado observado |
| --- | --- |
| `pytest -q` | 331 passaram (inclui o teste de tipos de registro DNS). |
| `ruff check .` / `ruff format --check .` | Passaram. |
| Frontend `npm run lint` / `format:check` | Passaram; o Prettier também formata os arquivos Markdown de conteúdo. |
| Frontend `npm run build` | Passou. O pacote principal não mudou de forma relevante. A área de conhecimento é carregada sob demanda num pacote de cerca de 790 kB (247 kB com gzip), e o Vite emite o aviso de pacote acima de 500 kB. |
| Frontend `npm test` | 45 passaram. Novos: validação de conteúdo, simulações, interpretação, front matter quebrado em linhas, e busca recursiva no teste de segurança. |
| Frontend `npm run test:e2e` | 13 fluxos passaram. Novos: área de conhecimento (pesquisa, artigo, protocolo, laboratório, ajuda, links das ferramentas, 404, largura móvel) e varredura de todos os laboratórios, protocolos, guias e artigos sem erros de execução, com axe em laboratórios e protocolos. |

Uma varredura de largura das 178 rotas em 1440, 768 e 390 px encontrou rolagem
horizontal causada por três defeitos de layout, todos corrigidos:

- a grade de fatos dos protocolos;
- os botões da lista de etapas, sem quebra de linha;
- o texto oculto absoluto nas tabelas roláveis, que não era recortado.

O E2E agora verifica a largura de laboratórios e protocolos no celular. A
verificação foi confirmada assim: sem a correção, o teste falha em `#labs/firewall`.

O teste E2E da área de conhecimento revelou um defeito: a pesquisa de Aprender
recebia o objeto de estado em vez do texto digitado e nunca retornava
resultados. O defeito foi corrigido. A verificação das referências exigiu
acesso à internet e foi feita à parte; os checks não acessam a rede.

Não foram validados leitor de tela real nem outros navegadores além do
Chromium. A revisão técnica do conteúdo foi feita por quem o escreveu; uma
revisão independente continua recomendada.
