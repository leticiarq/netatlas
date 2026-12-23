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
