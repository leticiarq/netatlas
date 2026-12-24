# Requisitos e arquitetura inicial

## Problema e público

Administradores de pequenas redes e profissionais de TI precisam responder perguntas práticas sobre endereçamento, conectividade e serviços sem depender de um conjunto fragmentado de ferramentas. NetAtlas pretende reunir diagnósticos compreensíveis e monitoramento progressivo em uma ferramenta leve, com resultados que também ajudem o operador a entender os conceitos envolvidos.

Público inicial: pequenas empresas, administradores de infraestrutura, profissionais de TI e pessoas que administram redes próprias ou autorizadas.

## Objetivos

- **Profissional:** fornecer ferramentas reproduzíveis para inventariar, diagnosticar e acompanhar redes autorizadas.
- **Educacional:** explicar fundamentos e limitações de cada medição, mantendo experimentos didáticos separados do produto.
- **Operacional:** começar com baixo consumo de recursos, dependências pequenas e execução local em Linux.

## Requisitos funcionais planejados

Estes são objetivos do produto; M00 a M08 estão implementadas dentro dos limites documentados; etapas posteriores seguem pendentes.

1. Calcular e validar endereçamento IPv4/IPv6, CIDR e VLSM.
2. Diagnosticar conectividade e inventariar interfaces/dispositivos em escopo autorizado.
3. Examinar DNS e serviços TCP/UDP/HTTP(S), com limites e timeouts explícitos.
4. Acompanhar rotas e desempenho e, futuramente, suportar SNMP e redes sem fio.
5. Analisar PCAPs fornecidos pelo operador e visualizar relações/topologias.
6. Evoluir a CLI para uma API REST e um dashboard somente se casos de uso justificarem.
7. Avaliar agentes remotos e persistência quando houver requisitos reais de implantação.

## Requisitos não funcionais

- Python 3.12+, Linux como primeira plataforma.
- Inicialmente monólito modular, instalável localmente e utilizável sem serviços externos.
- Dependências mínimas; componentes testáveis, documentação clara e checks reproduzíveis.
- Timeouts, escopo verificável e privilégios mínimos para operações de rede futuras.
- Não coletar nem persistir dados sensíveis sem necessidade e controle explícito do operador.

## Componentes implementados

| Componente | Responsabilidade |
| --- | --- |
| `src/netatlas/` | Pacote de produção; contém versão e entrada da CLI. |
| `netatlas.cli` | Parser, ajuda, opção de versão e ponto de extensão para futuros comandos. |
| `tests/` | Testes automatizados do comportamento público do pacote. |
| `docs/` | Requisitos, arquitetura e instruções de desenvolvimento. |
| `labs/` | Experimentos educacionais isolados, sem importação pelo produto. |
| GitHub Actions | Executar testes, lint, formatação, auditoria de dependências e busca de segredos. |
| `netatlas.interfaces` | Ler interfaces, contadores e rotas padrão locais via sysfs e `ip`. |
| `netatlas.diagnostics` | ICMP com `ping`, taxa observada e throughput TCP com `iperf3`. |
| `netatlas.discovery` | Consultar vizinhos e sondar pequenas faixas locais com ARP/NDP. |
| `netatlas.inventory` | Inventário JSON local, detecção de mudanças, limite de frequência e consulta OUI offline. |
| `netatlas.addressing` | Cálculos puros IPv4/IPv6, CIDR, VLSM e sobreposições com `ipaddress`. |
| `netatlas.routing` | Leitura das tabelas, consulta ao kernel e traceroute UDP limitado. |
| `netatlas.protocol_support` | Validação de destinos e URLs, conexões diretas e orçamento monotônico. |
| `netatlas.dns_protocol` | Consultas DNS com dnspython, limites de registros e resolução fixada para conexões. |
| `netatlas.protocols` | TCP, UDP DNS/echo, HTTP, TLS validado e diagnóstico web em etapas. |

A M07 acrescenta API e SQLite e a M08 acrescenta o dashboard React; não há daemon. M01 a M04 enviam tráfego somente em comandos ativos explícitos. O inventário M02 é um arquivo JSON local, necessário para identificar dispositivos novos e associações alteradas. A CLI usa `argparse`; M04 usa sockets, ssl e http.client da biblioteca padrão e dnspython para DNS.

## Decisões e alternativas

- **`src` layout:** impede que testes importem acidentalmente o código apenas por estarem na raiz; valida o pacote instalado. Alternativa: layout plano, mais simples no início, porém menos fiel à instalação real.
- **`argparse`:** biblioteca padrão, sem custo de dependência para ajuda/versão e comandos futuros. `Typer`/`Click` podem melhorar ergonomia se a CLI crescer, mas adicionariam dependências antes da necessidade.
- **Extras de desenvolvimento:** pytest, Ruff e pip-audit não são instalados por usuários do runtime. A alternativa seria ferramentas no ambiente global, menos reproduzível.
- **Checks no CI:** pytest/Ruff dão feedback rápido; pip-audit detecta advisories conhecidas e Gitleaks procura padrões de segredos. Esses scanners reduzem riscos, mas não provam ausência de vulnerabilidades ou segredos.
- **MIT:** licença permissiva e curta para facilitar adoção e redistribuição. Confirmar autoria e escolha de licença antes de uma publicação formal.
- **Endereçamento com `ipaddress`:** a biblioteca padrão valida os formatos e define as operações CIDR; aritmética de limites evita enumerar redes enormes. Cálculos binários manuais ficam em `labs/`.
- **Rotas via iproute2:** a consulta do kernel considera regras e tabelas reais; não simulamos sua decisão com os algoritmos dos labs. Traceroute usa o utilitário Linux com UDP, sem DNS, com sondas serializadas e timeout global.
- **dnspython na M04:** consultas MX/TXT/CNAME e transporte DNS com timeout exigem uma implementação DNS completa que a biblioteca padrão não oferece. A dependência evita criar um parser próprio; na M04 não havia outras dependências de runtime; a M07 usa o extra opcional `api`.
- **HTTP direto e sem redirecionamento automático:** uma conexão ao IP resolvido conserva o hostname original para TLS e Host. O servidor não expande o escopo autorizado por Location; limites de bytes e deadline se aplicam também a leituras fragmentadas.
- **TLS padrão seguro:** `ssl.create_default_context()` preserva validação de cadeia, hostname e datas. Não há repetição com contexto sem verificação. As fases do diagnóstico web compartilham a conexão TCP/TLS para relacionar as evidências à mesma amostra.

## Limitações conhecidas

- O diagnóstico M01 depende de Linux e de utilitários de sistema; consulte `docs/network-diagnostics.md`.
- A descoberta M02 depende de ferramentas ARP/NDP opcionais e de endereços locais acessíveis; consulte `docs/discovery.md`.
- Cálculos M03 são independentes de Linux; consultas e traceroute dependem de `ip`/traceroute Linux. Os flags de classificação seguem a versão instalada do Python.
- A resolução M04 usa DNS A/AAAA, sem reproduzir NSS/hosts/mDNS; `localhost` e IPs literais têm tratamento local. O diagnóstico fixa apenas o primeiro IP utilizável e não cobre múltiplos backends.
- Testes locais dependem de instalar as ferramentas do extra `dev`.
- O primeiro alvo é Linux; comandos que consultam o sistema ou geram tráfego são suportados apenas nessa plataforma.
- Auditoria de dependências cobre vulnerabilidades conhecidas e requer acesso ao índice de advisories durante a execução.
- Nenhum resultado de segurança substitui revisão de código, gestão de atualização ou autorização operacional.

## Escopo de segurança e autorização

O operador deve possuir a rede/sistema ou obter autorização explícita do responsável. Funcionalidades futuras devem declarar alvos, tráfego gerado, privilégios, limites e tratamento de dados. Coletas devem ser proporcionais ao caso de uso e dados reais não devem ir para fixtures ou logs públicos. Detalhes de tráfego e limites constam em `docs/network-diagnostics.md`, `docs/discovery.md`, `docs/addressing-routing.md` e `docs/protocols.md`.

## M05 — Packet Analysis

`netatlas.packets` implementa leitura limitada de PCAP clássico Ethernet,
interpretação de cabeçalhos, filtros, fluxos bidirecionais e estatísticas JSON.
O parser mantém somente metadados permitidos; bytes brutos são transitórios.
Não há dependências Python novas: Scapy foi dispensado neste subconjunto.
Captura usa o helper externo opcional `tcpdump`, separado do Python sem root,
e admite apenas SYN IPv4 com cabeçalhos fixos e sem payload. A M05 solicitada
substitui a proposta anterior de observabilidade histórica; ela é integrada na M06 abaixo.
Consulte [packet-analysis.md](packet-analysis.md) para limites e fundamentos.

## M06 — Monitoramento e auditoria básica

`monitor_config` valida o escopo e as políticas, `monitoring` integra M01/M02/M04
em ciclos seriais e calcula transições de alertas, `monitor_store` limita e
persiste snapshots privados com retenção e lock por arquivo, e `wireless`
consulta o enlace atual via iw/wpa_cli sem scan. A CLI oferece `monitor run`
e `monitor report`; a M06 isolada não acrescentou daemon, servidor, banco ou dependência nova.
M03/M05 continuam sob demanda e não geram tráfego automaticamente pelo monitor.
O material em [monitoring-security.md](monitoring-security.md) descreve campos,
limitações, privacidade e hipóteses; não há firewall, IDS, IPS ou SIEM próprio.


## M07 — Backend & Persistence

`api` oferece uma factory FastAPI e entrypoint local; `api_schemas` define o
contrato de transporte e `api_settings` configura autenticação e escopo pelo
ambiente. `persistence` guarda JSON versionado do motor em seis tabelas SQLite,
com transações, privacidade, retenção e conexões curtas. O extra opcional `api`
introduz FastAPI, Pydantic e Uvicorn somente para a implantação HTTP; a CLI
continua usando seus módulos existentes.

O adaptador reutiliza as APIs públicas de cálculo, sondas, descoberta, PCAP e
monitoramento. Snapshots M02/M06 são restaurados em temporários privados e
confirmados no SQLite junto às projeções; não existe uma segunda implementação
de inventário ou de regras de alerta. O helper privado `_save` do inventário
é reutilizado para restaurar seu formato sem duplicar a escrita atômica.

Uma instância por diretório e uma operação do motor por processo mantêm o modelo
serial. Consultas históricas podem ocorrer durante uma sonda. Sem filas, daemon,
Redis, Celery, PostgreSQL ou microsserviços. A API admite apenas IPs literais de
escopo autorizado no servidor e mantém limites mais estreitos que a CLI.
Schemas de transporte envelopam o JSON do motor com `schema_version=1`;
normalização e regras de negócio permanecem no motor. Veja
[backend-api.md](backend-api.md) para os contratos e tradeoffs operacionais.


## M08 — Frontend & Dashboard

O produto web fica em `src/netatlas/web`, com React/React DOM como dependências
runtime do bundle, Vite para build e ferramentas de desenvolvimento separadas.
Testes do cliente e navegador ficam em `tests/frontend`; não há novo serviço,
framework de estado, roteador externo ou biblioteca de gráficos. Componentes
React, hooks pequenos, navegação por fragmentos, CSS e SVG cobrem o escopo.
Node 22.18+ constrói os assets, servidos por FastAPI em `/ui/`; runtime Python
não invoca npm. O package-data permite distribuir os assets no wheel.

O cliente usa a mesma origem, token em memória e ações explícitas. A API mantém
a autoridade sobre autenticação, alvos e concorrência. Novos adaptadores expõem
`addressing.classify/cidr/vlsm`, filtros existentes de `packets.analyze` e uma
consulta de limites sem segredos. Regras e estatísticas continuam no motor.
Inteiros grandes são preservados em texto no transporte web. A tela Settings
não amplia o escopo autorizado, e captura privilegiada continua fora da API.

Playwright entrega requisições e assets à API real por stdio/TestClient, com
SQLite temporário e sondas substituídas, sem sockets INET. Há verificação axe,
fluxos de teclado e build de produção com CSP. Contratos, privacidade e limites
em [frontend-dashboard.md](frontend-dashboard.md).
