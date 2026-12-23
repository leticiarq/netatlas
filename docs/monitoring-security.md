# M06 — Network Monitoring & Security

A M06 integra os diagnósticos existentes em ciclos seriais e oferece auditoria
básica de uma lista explícita de serviços. Não implementa firewall, IDS, IPS ou
SIEM, nem identifica ataques. Usa somente a biblioteca padrão e as dependências
já existentes. Linux é a plataforma das consultas locais e dos locks de arquivo.

## Configuração e execução

Copie [monitoring.example.json](monitoring.example.json) e substitua o host e a
interface sintéticos por recursos próprios ou explicitamente autorizados. O
arquivo de exemplo não identifica uma rede real e não é executado pelos checks.

```bash
netatlas monitor run --config minha-config.json --authorized --cycles 10
netatlas monitor report
netatlas monitor report --state-file /CAMINHO/PRIVADO/monitor.json > resumo.json
```

`run` aceita `--state-file`; sem ele, usa
`$XDG_STATE_HOME/netatlas/monitor.json` ou `~/.local/state/netatlas/monitor.json`.
O padrão é **um ciclo**, não um daemon. `--cycles` aceita 1–10000. A saída JSON
é emitida ao terminar ou interromper; outro terminal pode consultar `report`
enquanto o monitor escreve snapshots atômicos. `report` não gera tráfego nem
precisa de autorização. Ctrl+C interrompe; SIGTERM solicita parada cooperativa.
A API `run_monitor(config, authorized=True, stop=threading.Event(), ...)` também
aceita cancelamento externo. A chamada em andamento termina dentro de seu
próprio timeout; a próxima medição não é iniciada. Ciclo incompleto não é salvo
como se estivesse completo. A CLI devolve JSON com `interrupted` e
`cycles_completed`; usa status 0 para uma execução com medições, mesmo se há
alertas. Erros de configuração/estado usam status 1 e uso inválido usa status 2.

`--authorized` confirma escopo para ICMP, cada host/porta/protocolo, resolvedores
DNS utilizados e interfaces locais. A aplicação não comprova a titularidade.
Não há descoberta ativa, varredura de portas, expansão por CIDR ou execução de
comandos vindos do JSON. Reutilizam-se M01 para ICMP/taxas, M02 para leitura
passiva de vizinhos e M04 para TCP/TLS/UDP DNS. M03 e M05 permanecem ferramentas
sob demanda: não há traceroute automático nem captura de tráfego no monitor.

A configuração é validada integralmente antes das sondas. Objetos com campos
desconhecidos, valores não finitos, booleanos no lugar de números, hosts/portas
inválidos e duplicatas são recusados. O arquivo deve ser regular, sem symlink,
e ter até 64 KiB. Não há campos para credenciais, URLs ou comandos arbitrários.

| Campo | Significado e limites |
| --- | --- |
| `targets` | Até 16 hosts distintos, cada um com `host`, `icmp` e `services`. |
| `icmp` | Booleano, padrão true; três Echo Requests com intervalo de 0,2 s e timeout de resposta de 1 s. |
| `services` | Até 8 por host, 32 no total; protocolo `tcp`, `tls` ou `udp_dns`, com porta explícita 1–65535. |
| `expected` | `available` (padrão) ou `closed`; closed requer TCP e espera recusa explícita. |
| `min_tls_version` | `TLSv1.2` (padrão) ou `TLSv1.3`; compara a versão negociada de um TLS validado. |
| `interfaces` | Até 8 nomes locais explícitos; sem eles não há coleta local. |
| `neighbors`, `wireless` | Booleanos, padrão false, requerem interfaces explícitas. |
| `interval_seconds` | 5–86400, padrão 60, pausa mínima **após** terminar o ciclo. |
| `timeout_seconds` | 0,2–10, padrão 2, orçamento por diagnóstico de serviço incluindo DNS. |
| `retention_days` | 1–90, padrão 7, idade máxima de amostras/eventos/baselines. |
| `max_samples` | 1–10000, padrão 1000; é teto, não garantia de janela completa. |

Não há concorrência entre sondas. São no máximo 48 Echo Requests e 32
verificações de serviço por ciclo. A cadência não tenta compensar ciclos lentos
com rajadas. Um lock não bloqueante impede duas execuções sobre o mesmo
histórico; a próxima data de coleta é reservada em disco antes das sondas e
respeitada ao reiniciar. Após interrupção, permanece ao menos a reserva da
cadência desde o início da tentativa. Não há lock global entre usuários ou
arquivos diferentes; não duplique configurações para o mesmo escopo. Datas de
cadência usam UTC; um salto do relógio pode afetá-las. A espera de reinício é
limitada a um intervalo configurado para tolerar recuo de relógio. Timeouts das
sondas usam os mecanismos limitados dos módulos existentes; ICMP tem orçamento
de processo de até 6,6 s por destino. Consultas Wi-Fi têm timeout de 2 s cada.

TCP inicia e fecha uma conexão sem enviar dados de aplicação. TLS envia o
handshake e usa a cadeia de confiança do sistema, datas e hostname; não há retry
sem validação. UDP DNS envia uma consulta A para `example.test` ao host e porta
listados, sem fallback TCP. Hosts DNS podem provocar consultas A/AAAA e fallback
TCP conforme M04; IP literal dispensa resolução. Não há HTTP GET, teste de
throughput, autenticação ou coleta de conteúdo durante o monitoramento.

## Histórico, retenção e minimização

O diretório novo é criado com modo 0700 e os arquivos de estado/lock com 0600.
Estado existente requer o dono atual e nenhum acesso de grupo/outros. Não execute
o monitor como root; `ping`, `iw` e `wpa_cli` devem ser configurados pelo
administrador com o acesso mínimo necessário. O monitor não eleva privilégios.
Use diretório privado controlado pelo usuário; não coloque estado em diretórios
compartilhados modificáveis por outros usuários.

O histórico contém configuração normalizada, amostras, eventos, dispositivos,
estado dos alertas e próxima data de execução. IP/MAC e padrões de comunicação
são sensíveis, mesmo sem payload. Não são guardados SSID/BSSID, chaves, registros
DNS, identidades completas de certificados ou mensagens de erro remotas. A
coleta Wi-Fi pode receber esses identificadores transitoriamente na saída dos
utilitários; somente os campos permitidos são selecionados para a saída/estado.
Redirecionar stdout cria um arquivo segundo a umask do seu shell; proteja também
relatórios exportados. Nunca publique inventário ou dados reais no repositório.

A escrita usa temporário privado e substituição atômica; uma falha preserva o
snapshot anterior. Não há migração silenciosa ou descarte de JSON corrompido.
Amostras antigas são removidas a cada ciclo por idade e quantidade; eventos
retidos têm teto de `min(10000, 4 × max_samples)`. Baselines de dispositivos
expiram com a mesma idade, com teto de 1024 dispositivos e 16 IPs por MAC; são
admitidas até 256 observações de vizinhos por ciclo. Estado de alertas tem até
512 chaves. O JSON em disco tem teto de 16 MiB: se necessário, remove metades
das amostras/eventos mais antigos até caber. Memória permanece limitada pelos
mesmos registros, mas objetos Python e serialização consomem mais que o JSON.
A troca atômica pode ocupar temporariamente dois snapshots no disco.

`report` aplica retenção à visão em memória; não modifica o arquivo enquanto um
monitor pode estar escrevendo. Sem novas execuções, não existe coletor em segundo
plano para apagar o arquivo antigo. Se for encerrar o uso, remova o histórico e
as exportações conforme sua política. Outro arquivo é exigido se a configuração
mudar: isso separa escopos, baselines e políticas e evita misturar denominadores.
O inventário M02 tem retenção própria e não é alterado pelo monitor.

## Alertas, política e limites de interpretação

Os limites ficam em `thresholds`:

| Campo | Padrão | Condição |
| --- | --- | --- |
| `latency_ms` | 100 ms | RTT médio da amostra maior que o limite. |
| `loss_percent` | 20% | Perda ICMP maior que o limite. |
| `latency_factor` | 2 | RTT maior que fator × mediana recente, com ao menos 3 valores nas 5 amostras anteriores. |
| `utilization_percent` | 80% | Máximo de RX/TX dividido pela capacidade nominal, maior que o limite. |
| `tls_expiry_days` | 30 | Dias restantes menores ou iguais ao limite. |
| `consecutive` | 2 | Amostras consecutivas necessárias para abrir e recuperar um alerta. |
| `require_tls` | false | Se true, um endpoint TCP alcançável sem verificação TLS na configuração gera alerta de cobertura da política. |

Intervalos aceitos: latência 0,1–60000 ms; perda e utilização 0–100%; fator
1,1–100; expiração 0–365 dias; confirmação 1–10. A baseline relativa é uma
mediana móvel, não uma referência imutável: pode se adaptar a degradações
prolongadas; o limite absoluto continua sendo avaliado. Não se infere
congestionamento apenas a partir de RTT elevado.

Abertura (`alert_opened`) e recuperação (`alert_recovered`) são registradas uma
vez por transição, sem notificações repetidas durante o mesmo estado. Amostras
desconhecidas quebram a confirmação, mas não encerram alertas ativos. Um alerta
TLS de certificado só recupera com verificação bem-sucedida, não com recusa de
conexão. Não há envio de email, webhook ou mensagens externas. Eventos e alertas
podem desaparecer ao expirar a retenção; uma nova baseline pode voltar a
registrar o dispositivo como novo.

A política verifica somente os endpoints listados: `expected: closed` alerta
quando TCP conecta; timeout não confirma fechamento. TLS inválido gera condição
de certificado; expiração e versão só são avaliadas após handshake validado.
`require_tls` com uma sonda TCP simples revela **ausência de evidência TLS nessa
configuração**, não prova que o servidor opera em texto claro. Configure
`protocol: tls` para verificar TLS na porta autorizada. UDP DNS não é abrangido
pela exigência de TLS. Isso não constitui uma auditoria completa de serviços,
criptografia, revogação ou configuração do servidor.

Vizinhos somente em estado `REACHABLE`, com IP/MAC válidos e nas interfaces
selecionadas, atualizam o inventário. O primeiro aparecimento gera `new_device`;
novo IP do mesmo MAC gera `mac_new_ip`; IP antes associado a outro MAC gera
`ip_mac_changed`. A repetição da mesma associação não produz novo evento.
"Novo" significa novo na baseline retida; DHCP, mobilidade e MAC aleatório são
explicações possíveis. Cache conflitante é limitado e sinalizado; não confirma
spoofing nem ataque. Sem observação atual não se declara um dispositivo ausente.

## Relatório

O JSON inclui `devices`, `availability`, `performance`, últimas `interfaces` e
`wireless`, `events`, `alerts`, `possible_problems`, `limitations` e `history`.
Disponibilidade ICMP é a fração de amostras com pelo menos uma resposta, não uma
proporção do tempo ligado. Perda agregada usa totais enviados/recebidos. Latência
agregada é a média dos RTTs médios das amostras que receberam resposta, sem
ponderar pelo número de respostas. Erros de medição são contados como
`unknown_samples`, não como falha comprovada do host.

Para serviços, `success_percent` usa verificações conclusivas: TCP conectado,
TLS validado ou DNS confirmado contam como sucesso; recusa e falha TLS observada
contam como falha. Timeout, erro DNS e silêncio UDP ficam fora desse denominador
e aparecem como desconhecidos. Uma alta fração de desconhecidos reduz a força
da conclusão; não interprete 100% em uma única amostra como SLA. A condição
`measurement` permite alertar sobre desconhecidos repetidos. Para serviços
esperados fechados, a disponibilidade ainda descreve acessibilidade; o alerta
separado descreve a violação da política. `mean_successful_check_ms` considera
somente sucessos: TCP mede conexão; TLS mede conexão e handshake; DNS UDP mede a troca DNS. A resolução inicial
do hostname não entra nesses tempos, mas usa o mesmo orçamento de timeout.

Taxas vêm de uma amostra local de 0,2 s; contadores reiniciados ou ausentes não
viram taxas negativas. Capacidade nominal ausente torna utilização percentual
`null`; não se estima capacidade Wi-Fi a partir do tráfego observado. RX/TX são
separados e o percentual usa o máximo, sem somar direções full duplex. A taxa
pode exceder a nominal por virtualização, offload ou intervalo curto; não é
prova de congestionamento. Todas as métricas dependem das amostras retidas.

## Estado Wi-Fi disponível no sistema

Com `wireless: true`, a existência de `/sys/class/net/INTERFACE/wireless` habilita
`iw dev INTERFACE link` e `wpa_cli -i INTERFACE status`. São consultas locais:
sem `scan`, modo monitor, desconexão ou configuração da interface. Drivers,
NetworkManager, permissões e disponibilidade dos utilitários afetam a cobertura.
Não são consultados perfis nem segredos de conexões salvas.

Retorna intensidade em dBm, frequência em MHz, canal derivado para faixas comuns
2,4/5/6 GHz, bitrate nominal TX reportado por `iw`, estado de conexão e campos
`key_mgmt`, `pairwise_cipher`, `group_cipher`, `wpa_state`, `pmf` quando presentes.
Campos ausentes são `null`/vazios e o status explica indisponibilidade. Os nomes
de segurança são os informados pelo sistema; um campo isolado não certifica
WPA2/WPA3 nem cobertura de PMF. Canal derivado não é validação de regulamentação,
largura do canal ou disponibilidade legal de uma frequência.

## Fundamentos

Monitoramento compara observações repetidas com objetivos e baselines. Uma
medição é evidência daquele instante e método; disponibilidade de serviço,
alcançabilidade IP e resposta ICMP são propriedades diferentes. Lacunas não
podem ser preenchidas como sucesso ou fracasso inventado. Congestionamento
ocorre quando a demanda excede recursos de transmissão ou processamento,
criando filas, atraso e descarte. RTT/perda podem sugerir esse cenário, mas
filtros, Wi-Fi, servidores e ICMP limitado também afetam os resultados.

QoS prioriza, classifica e agenda tráfego, podendo aplicar shaping/policing e
marcação DSCP. Priorizar não cria capacidade; escolhas de justiça, atraso e
perda precisam de objetivos e medição. A M06 não modifica QoS do host ou rede.

IEEE 802.11 define redes locais sem fio. O meio é compartilhado; sinal, ruído,
interferência, retransmissões, largura de canal e contenção influenciam o
throughput. Taxa nominal do enlace não é taxa útil. Frequências de 2,4, 5 e
6 GHz têm canais e larguras diferentes; a disponibilidade depende do domínio
regulatório e do equipamento. Canais sobrepostos podem competir mesmo com
nomes distintos; canal primário não descreve toda a largura ocupada.

WPA2 e WPA3 são famílias de segurança Wi-Fi com modos pessoais e empresariais.
WPA2 pessoal normalmente usa PSK; WPA3 pessoal usa SAE. Modos empresariais usam
802.1X/EAP. Modos de transição e parâmetros do sistema precisam ser examinados
para saber o que foi negociado; a presença de WPA3 em um anúncio não significa
que toda conexão usa esse modo. Nunca colete ou publique senhas/chaves para
realizar esse inventário.

Segmentação separa grupos com necessidades e níveis de confiança diferentes.
VLAN (802.1Q) separa domínios de broadcast no enlace; tráfego entre VLANs depende
de roteamento e de política. Uma VLAN sozinha não impõe todas as regras de
acesso. NAT traduz endereços; PAT também diferencia portas para compartilhar
um endereço externo. NAT/PAT não substituem autorização nem política de firewall.

Firewall aplica regras de tráfego, normalmente considerando endereços, portas,
protocolos e estado. IDS observa e sinaliza indícios; IPS pode bloquear tráfego
no caminho. Eles exigem configuração, contexto e tratamento de falsos positivos.
Esta etapa não tenta substituí-los e não chama anomalias de ataques confirmados.

TLS protege a comunicação e permite autenticação por certificados quando cadeia,
nome e datas são validados. Uma conexão TCP bem-sucedida não fornece essa
evidência. Um certificado inválido impede a verificação segura e pode decorrer
de erro operacional; não demonstra interceptação. O princípio do menor
privilégio limita execução, dados e capacidades ao necessário: usuário comum,
sondas explícitas e helpers do sistema com permissões restritas, sem root para
a aplicação inteira.

## Laboratório e validação

`python labs/network_controls.py` demonstra segmentação VLAN, mapeamentos PAT,
uma matriz declarativa de acesso e escalonamento de filas sobre dados sintéticos.
É uma simulação finita offline; não implementa nem configura firewall/NAT/QoS
do sistema e não abre sockets. Sua saída não mede desempenho real.

Os testes substituem sondas, relógio, espera e utilitários por fixtures; não há
checks de rede. Para conferência manual autorizada, compare o JSON com os
comandos já documentados em M01/M02/M04 e, no Wi-Fi local, `iw dev INTERFACE link`
e `wpa_cli -i INTERFACE status`, sem publicar identificadores. Observe em dois
ciclos o início e a recuperação de um serviço de laboratório configurado.
Resultados efetivamente executados e limitações em [development.md](development.md).
