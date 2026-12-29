# M07 — Backend & Persistence (etapa 08)

A API REST usa FastAPI e SQLite da biblioteca padrão, em um processo Linux sem
root. Os adaptadores chamam o motor M01–M06; cálculos, parsing PCAP, sondas,
transições de alertas e auditoria TLS continuam nos módulos existentes.
A CLI continua independente: instale o extra `api` para executar o servidor.

## Instalação e execução local

```bash
python -m pip install -e '.[api,dev]'
# Gerar um segredo local, sem salvá-lo no repositório ou histórico do shell.
export NETATLAS_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
netatlas-api
```

O bind padrão é `127.0.0.1:8000`. Não use sudo/root. O servidor recusa UID efetivo
zero e uma segunda instância sobre o mesmo diretório. Não use múltiplos workers,
reload ou múltiplas réplicas para contornar esses limites. `netatlas-api` configura
um worker, ignora forwarded headers e desativa access logs do Uvicorn. Também é
possível usar `netatlas.api:create_app` como factory ASGI, conservando essas opções
de implantação; o entrypoint é a configuração recomendada.

Swagger está em `/docs` e o contrato OpenAPI em `/openapi.json`. Essas duas
rotas não expõem estado privado; as demais exigem `Authorization: Bearer TOKEN`,
inclusive consultas passivas. Preflights CORS não exigem token e retornam somente
a política de acesso; também obedecem aos limites e à restrição de clientes locais.
No Swagger, use **Authorize**. Não envie o token
por URL, query string ou corpo. O segredo não é persistido no SQLite.
Consulte os [mecanismos de segurança do FastAPI](https://fastapi.tiangolo.com/tutorial/security/first-steps/).

Exemplo offline de cálculo com o servidor local iniciado manualmente:

```bash
curl --fail http://127.0.0.1:8000/api/v1/addressing/subnet \
  -H "Authorization: Bearer $NETATLAS_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"network":"192.0.2.130/25"}'
```

## Configuração do servidor

Variáveis desconhecidas com prefixo `NETATLAS_` são recusadas. Não existe endpoint
para alterar credenciais, redes, portas, bind, CORS ou limites do servidor.

| Variável | Padrão e significado |
| --- | --- |
| `NETATLAS_TOKEN` | Obrigatória; segredo com pelo menos 32 caracteres. Gere aleatoriamente e mantenha privado. Todos os portadores têm acesso administrativo ao escopo autorizado. |
| `NETATLAS_STATE_DIR` | `~/.local/state/netatlas/api`; diretório privado 0700 do usuário atual. |
| `NETATLAS_HOST` | `127.0.0.1`; IP literal do bind. |
| `NETATLAS_PORT` | 8000, entre 1024 e 65535. |
| `NETATLAS_ALLOW_REMOTE` | false; bind e clientes remotos requerem true explicitamente. |
| `NETATLAS_ALLOWED_NETWORKS` | Vazia; lista de CIDRs canônicos separados por vírgula. Sem configuração não há sondas ativas. Prefira `/32` e `/128`. |
| `NETATLAS_ALLOWED_PORTS` | Vazia; portas separadas por vírgula, necessárias para TCP/UDP/DNS/HTTP/TLS e traceroute. |
| `NETATLAS_CORS_ORIGINS` | Vazia; origens exatas separadas por vírgula, sem curingas, credenciais, caminho ou barra final. |
| `NETATLAS_REQUESTS_PER_MINUTE` | 60; janela global de 60 s, 1–600, incluindo tentativas inválidas e documentação. Reinicia ao reiniciar o servidor. |
| `NETATLAS_MAX_BODY_BYTES` | 2.000.000; teto 1.024–4.000.000 bytes, aplicado também a corpos em chunks. |
| `NETATLAS_RETENTION_ROWS` | 1000 por tabela pública, ajustável 1–10000. |
| `NETATLAS_ATLAS_ENABLED` | true; rotas do Atlas. |
| `NETATLAS_ATLAS_SEMANTIC_ENABLED` | true; usa a busca semântica quando o extra, o modelo e os vetores existem. Com false, só a busca textual. |
| `NETATLAS_ATLAS_AI_ENABLED` | false; Atlas IA com o provedor experimental (Ollama local). Ver [arquitetura do Atlas](assistant/architecture.md). |

Definir CIDRs/portas é a autorização explícita do operador para sondar recursos
próprios ou autorizados. A autenticação identifica quem possui o token; não
comprova propriedade de uma rede. Não configure faixas amplas sem necessidade.
Para acesso por outros dispositivos, configure token, escopo mínimo e CORS,
use TLS em um proxy controlado e filtre clientes por firewall. Prefira manter o
backend em loopback e liberar acesso remoto apenas através desse proxy.
Não exponha diretamente HTTP sem TLS: o token Bearer não protege o transporte.
Não há contas, RBAC, emissão de tokens ou autenticação de terceiros nesta etapa.
Rotacione o token via ambiente e reinicie o processo.

## Endpoints

Todos os caminhos abaixo têm prefixo `/api/v1`. JSON de entrada rejeita campos
desconhecidos, coerção de strings para números e booleanos no lugar de números.
`GET` não inicia sondas; operações com tráfego usam `POST` explicitamente.

| Método e caminho | Entrada / resultado |
| --- | --- |
| `GET /overview` | Interfaces, gateways, contagens de observações de dispositivos e alertas ativos. |
| `GET /interfaces` | Inspeção local M01, sem sondas. |
| `GET /devices` | Inventário persistido paginado. |
| `POST /devices/refresh` | Sem corpo; atualiza observações a partir de vizinhos REACHABLE M02, sem scan. |
| `POST /diagnostics/connectivity` | `{ "host": "192.0.2.1", "timeout": 2 }`; um ICMP Echo, intervalo 0,2 s. |
| `POST /diagnostics/protocols` | `{ "host": "192.0.2.1", "port": 443, "protocol": "tls", "timeout": 2 }`. Protocolos: tcp, tls, udp_dns, dns, http, https. DNS admite `domain`, padrão example.test, e `record_types` opcional (subconjunto sem repetição de A, AAAA, CNAME, MX, TXT; ausente consulta os cinco; recusado com 422 em outros protocolos). |
| `POST /addressing/address` | `{ "address": "2001:db8::1" }`; classificação M03, sem sondas. |
| `POST /addressing/cidr` | `{ "networks": ["192.0.2.0/24"], "new_prefix": 25 }`; agregação, sobreposição, subdivisão; `supernet_prefix` alternativo. |
| `POST /addressing/vlsm` | `{ "network": "192.0.2.0/24", "requirements": ["100", "50"], "point_to_point": false }`; demandas inteiras ou texto decimal positivo exato de até 39 dígitos. |
| `POST /addressing/subnet` | `{ "network": "192.0.2.130/25" }`; calculadora M03 IPv4/IPv6. |
| `POST /routing/trace` | `{ "host": "192.0.2.1", "max_hops": 8, "timeout": 1 }`; traceroute UDP M03, uma sonda por salto. |
| `POST /packets/analyze` | `{ "pcap_base64": "BASE64_DO_PCAP", "count": 100 }`; PCAP Ethernet clássico fornecido pelo operador, sem captura. |
| `PUT /settings/monitor` | `{ "config": { "targets": [{ "host": "192.0.2.1" }] } }`; valida/persiste configuração M06. |
| `GET /settings/server` | Escopo e limites efetivos, somente leitura; sem token nem caminhos privados. |
| `GET /settings/monitor` | Configuração do monitor, ou data null se ausente. |
| `POST /monitoring/run` | Sem corpo; executa um ciclo M06 usando configuração salva. |
| `GET /monitoring` | Último relatório confirmado, ou null; não coleta. |
| `GET /metrics` | Amostras do monitor paginadas. |
| `GET /events` | Eventos retidos pelo motor, paginados. |
| `GET /alerts` | Alertas ativos do último ciclo, paginados. Recuperações constam nos eventos. |
| `GET /security/audit` | Alertas, hipóteses e limitações da política M06, ou null. |
| `POST /security/tls?port=443` | Corpo host/timeout; verificação TLS M04 validada, sob demanda. |
| `GET /diagnostics/history` | Resultados concluídos de cálculo, sondas, análise e monitoramento, paginados. |

IPs são exemplos documentais; não constituem autorização. Endpoints ativos
aceitam somente IPs literais no CIDR permitido. Nomes DNS como destino, zonas
IPv6, IPv4 mapeado em IPv6, multicast, unspecified, reservados e link-local
(incluindo metadata link-local) são recusados. Não há resolução/rebinding DNS
do destino. Em `dns`, `host` é o servidor DNS autorizado; `domain` é a pergunta
validada pelo motor, sem uso do resolvedor padrão. HTTP(S) monta uma URL com IP,
porta e caminho `/` fixo: sem URL arbitrária, proxy, credenciais ou redirect.
TLS verifica certificado para o **IP literal**; serviços com certificado apenas
para nome DNS podem falhar corretamente. A CLI conserva suporte a nomes conforme
M04, fora da API. UDP DNS envia uma consulta limitada para example.test ou o
domínio explícito. ICMP não consulta a lista de portas. Traceroute exige na lista
de portas todo o intervalo de 33434 a `33434 + max_hops`, inclusive; a checagem
conservadora inclui a porta base e o último incremento antes de executar M03.
Com `max_hops=2`, autorize `33434,33435,33436`; para o máximo de 16 saltos,
autorize de 33434 a 33450, enumerando as portas separadas por vírgula.
Sem o intervalo completo, a API retorna 403 sem iniciar o processo.
O incremento por sonda segue o
[traceroute Linux](https://man7.org/linux/man-pages/man8/traceroute.8.html).

Não são expostos comandos livres, caminhos do servidor, captura privilegiada,
scan de redes, throughput iperf ou execução periódica em daemon. A auditoria
básica verifica os serviços explicitamente configurados e preserva as limitações
da M06; não identifica ataques nem substitui auditoria completa.

## Contratos, erros e limites

Respostas de operação usam `{ "schema_version": 1, "data": ... }`. `data`
preserva o JSON do motor, documentado nos guias M01–M06. Os schemas OpenAPI
incluem entradas completas, envelope versionado, registros, páginas e erros;
o conteúdo variável do motor é `JsonValue`, sem conversão para regras paralelas.
Inteiros IPv6 grandes exigem cuidado com a precisão de Number em JavaScript.

Coleções aceitam `limit` (padrão 50, 1–100) e `offset` (padrão 0, até 1.000.000).
Retornam `{total, limit, offset, items}`, em ordem de id decrescente. Cada item
contém id, created_at UTC, schema_version e data. Uma página e seu total usam o
mesmo snapshot SQLite. Novas gravações entre páginas podem deslocar offsets.
IDs de projeções do monitor não são identificadores permanentes de entidades.
Observações de inventário e monitoramento têm origens separadas; o mesmo
MAC/interface pode aparecer nas duas fontes e a contagem não é de ativos únicos.

Erros têm somente `{ "error": "mensagem pública" }`, sem eco do corpo ou texto
do processo remoto. Códigos: 400 rejeição/recurso indisponível no motor, 401 token
inválido/ausente, 403 fora do escopo, 408 envio do corpo expirado, 409 operação
ocupada/configuração incompatível, 413 corpo grande, 422 validação, 429 frequência,
502 falha de SO/rede, 503 SQLite ocupado/indisponível ou capacidade de requisições,
504 timeout (inclusive de subprocesso encapsulado pelo motor) e 500 falha
inesperada. Preflights CORS rejeitados usam o mesmo envelope JSON com status 400.
Estados diagnósticos como timeout de TCP,
recusa e silêncio inconclusivo de UDP podem ser resultados HTTP 200 do motor;
isso não é uma afirmação de sucesso da conectividade.

Há até oito requisições ASGI admitidas e uma operação do motor por processo,
sem fila de tarefas. Conflitos retornam 409; consultas ao SQLite continuam
possíveis durante sondas. Locks SQLite esperam no máximo 2 s. Uvicorn limita
concorrência a 16 e keep-alive a 5 s. Um cliente tem 5 s para enviar todo o corpo.
Os limites globais não confiam em X-Forwarded-For; um cliente pode esgotar a cota
compartilhada, portanto não se trata de proteção contra DDoS.

Sondas de protocolo compartilham orçamento de 0,5–5 s. ICMP usa um pacote,
resposta de 1–5 s e timeout de processo M01; traceroute admite 1–16 saltos,
timeout de 0,5–3 s e orçamento total M03 de até 56,2 s. Upload base64 tem no
máximo 1.500.000 caracteres; PCAP bruto não é persistido, há até 1000 pacotes
analisados. Apenas metadados resultantes vão ao histórico. Arquivos transitórios
ficam em diretórios privados e são removidos ao sair da operação.

Monitoramento permite quatro IPs, quatro serviços no total, duas interfaces,
intervalo de 5 s, timeout de serviço de 0,2–2 s e até 100 amostras. Os schemas
preenchem esses defaults; o parser M06 valida as demais políticas. O ciclo
reutiliza os timeouts finitos das consultas e sondas M01/M02/M04/M06; não há
cancelamento forçado de threads nem um novo timeout que deixe sondas órfãs.
Requisições concorrentes não iniciam outra operação. Um ciclo completo pode
levar dezenas de segundos. A cadência, baseline e alertas são restaurados do
SQLite após reinício; mudança de configuração normalizada requer outro
diretório, evitando mistura de escopos. Falha de coleta preserva a reserva de
cadência escrita pelo motor, sem publicar amostras incompletas.

## Persistência e privacidade

`netatlas.sqlite3` tem modo 0600, diretório 0700 e dono atual. Symlink/FIFO no
arquivo e diretório inseguro são rejeitados. Use um diretório controlado pelo
usuário, nunca compartilhado. Arquivos SQLite são ignorados pelo Git. Não há
criptografia em repouso: proteja o disco e as cópias conforme sua política.

O schema SQLite v1 contém seis tabelas: devices, diagnostics, metrics, events,
alerts e settings. Cada registro guarda JSON do motor, chave interna opcional,
id e timestamp. Os snapshots canônicos M02/M06 ficam em settings; temporários
privados adaptam suas APIs de arquivo existentes durante uma operação. Cada
transação abre e fecha sua conexão. Relatório, histórico e projeções de um ciclo
são confirmados juntos ou sofrem rollback juntos. Valores SQL usam parâmetros;
identificadores de tabelas vêm de conjuntos fixos, nunca da requisição.

O monitor é uma coleta sob demanda. SQLite não agenda tarefas, não importa
arquivos da CLI automaticamente e não compartilha o histórico JSON padrão dela.
As projeções são substituídas a partir do estado confirmado, evitando duplicar
eventos do motor. Inventário passivo e observações do monitor são preservados
separadamente. Histórico guarda operações concluídas; erros HTTP não produzem
um diagnóstico fictício. Uma falha de persistência pode ocorrer depois da sonda:
rollback não desfaz tráfego já enviado; não há garantia de execução exatamente
uma vez, inclusive na reserva de cadência em caso de falha do SQLite.

Cada tabela pública tem teto de linhas e de 32 MiB de JSON, por registro 16 MiB.
O banco tem teto de páginas equivalente a 256 MiB; journal/transações podem
ocupar espaço adicional temporário. Snapshots internos têm teto de 16 MiB e
número fixo de chaves usadas pelo servidor. O motor mantém sua retenção por idade
e quantidade; a API limita snapshots do monitor a 100 amostras. Expiração só
ocorre em novos ciclos, sem coletor em segundo plano. Exclusões podem manter
páginas livres no arquivo SQLite; isso não apaga fisicamente dados do disco.
Não persista payloads, tokens ou PCAP bruto. Resultados podem conter IP/MAC,
registros DNS, metadados de certificados e padrões de comunicação: são privados.
Apague o diretório de estado e backups ao encerrar o uso, com o servidor parado.

Logs da API contêm somente categoria de exceção e status. Erros inesperados são
capturados antes de chegar ao logger de tracebacks do servidor. Não habilite
access logs com query strings, logging de corpos/cabeçalhos ou debug de terceiros
em produção. Bibliotecas e proxies externos precisam da mesma política de logs.

## Verificação

Instale `.[api,dev]`, execute pytest/Ruff conforme development.md. Testes usam
TestClient/ASGI em processo, SQLite temporário e respostas sintéticas. O fixture
da API permite somente socketpair AF_UNIX necessário ao event loop; sockets
INET e resolução real continuam proibidos. Nenhuma sonda/captura real é feita.
Testes não substituem validação manual de implantação, TLS do proxy ou
interoperabilidade com equipamentos. Resultados reais e autorrevisão constam
em [development.md](development.md).


## Integração M08

O build React é servido em `/ui/` quando `src/netatlas/web/dist/index.html`
existe ao iniciar a factory. Apenas GET/HEAD dos assets dispensam Bearer;
política de clientes locais, limites de admissão e frequência continuam ativos.
A CSP estrita aplica-se ao dashboard e seus assets, sem alterar o bootstrap
Swagger da M07. Veja [frontend-dashboard.md](frontend-dashboard.md).

`POST /packets/analyze` também admite `protocol` (Ethernet, ARP, IPv4, IPv6,
ICMP, TCP, UDP ou DNS), `host` (IP literal) e `port` (0–65535), opcionais.
Reutiliza filtros do parser M05 sobre o prefixo examinado, sem executar sondas.
Os adaptadores de endereçamento preservam as regras e limites M03 (até 256 redes
ou demandas, sem enumerar redes enormes) e registram resultados no histórico.
O cliente mantém inteiros IPv6 grandes como texto para evitar arredondamento.
`GET /settings/server` informa redes/portas autorizadas, acesso remoto, cota,
tamanho máximo de corpo, retenção por linhas e limites do monitor. Não há PUT
para essas configurações: o ambiente do servidor continua sendo a autoridade.
