# M04 — Network Protocols

## Uso autorizado

Todos os comandos desta etapa geram tráfego e exigem `--authorized`, tanto na
CLI quanto na API Python. A autorização deve cobrir o serviço, a porta, o
resolvedor DNS e, no diagnóstico integrado, o ICMP até o destino. A aplicação
não consegue comprovar a titularidade. Não há varredura de portas nem expansão
automática de destinos. Use apenas hosts próprios ou autorizados.

```bash
netatlas protocols tcp 127.0.0.1 8765 --authorized
netatlas protocols udp 127.0.0.1 8765 --protocol echo --authorized
netatlas protocols dns example.test --server 127.0.0.1 --type A AAAA MX --authorized
netatlas protocols http http://127.0.0.1:8080/ --authorized
netatlas protocols tls HOST_AUTORIZADO --port 443 --authorized
netatlas diagnostics web https://HOST_AUTORIZADO/ --authorized
```

Os exemplos de loopback requerem servidores de laboratório locais. Os nomes
documentais e placeholders devem ser substituídos por serviços autorizados.
As saídas são JSON. Erros de entrada terminam com código 1 (ou 2 no parser);
um diagnóstico executado retorna código 0 mesmo quando relata falha do serviço.
Consuma os campos `status` e as etapas ao automatizar a CLI.

## Validação, escopo e limites

Hosts aceitam um único IP unicast ou nome DNS ASCII; nomes internacionalizados
devem ser fornecidos em punycode. Portas variam de 1 a 65535. Endereços
multicast, não especificados e zonas IPv6 `%interface` são recusados. URLs
aceitam apenas HTTP/HTTPS, até 2048 caracteres ASCII, sem espaços, controles
ou credenciais embutidas. Use percent-encoding para caracteres do caminho
quando necessário. Fragmentos não são enviados ao servidor.

O timeout padrão é 5 s, configurável entre 0,2 e 10 s. Um orçamento monotônico
é compartilhado entre DNS, TCP, TLS, envio e leitura da resposta. Cada leitura
ajusta o tempo restante; enviar bytes lentamente não reinicia esse orçamento.
A exaustão do tempo em DNS pode impedir as etapas seguintes, sem comprovar
problema nessas etapas. As medições usam relógio monotônico; datas de certificado
usam UTC e dependem da correção do relógio local.

O diagnóstico integrado acrescenta um único ICMP Echo com espera de 1 s e
timeout do processo de até 5 s. Seu tempo é contabilizado separadamente para
não consumir o orçamento TCP/TLS/HTTP. Assim, o total de rede é limitado pelo
timeout configurado mais esse orçamento ICMP. `ping` ausente ou sem permissão
aparece como `unavailable`; as etapas de serviço continuam.

Os comandos TCP/TLS/HTTP abrem uma única conexão ao primeiro IP utilizável
da resolução (A antes de AAAA), sem repetir em outros endereços. Isso não
representa toda a configuração de um serviço com múltiplos IPs. Os endereços
são resolvidos uma vez e fixados para a conexão; HTTPS preserva o hostname
original na validação e no SNI, quando aplicável. Não são usados proxies do
ambiente nem são seguidos redirecionamentos automaticamente.

## TCP e UDP

`protocols tcp HOST PORTA` mede o estabelecimento TCP, separando a resolução
DNS do `connect_ms`. `connected`, `refused`, `timeout` e `error` descrevem a
tentativa. Conexão aceita não comprova o funcionamento da aplicação; recusa
pode decorrer de ausência do serviço ou rejeição por política. Timeout não
identifica sozinho a causa. A conexão é fechada sem payload de aplicação.

`protocols udp HOST PORTA` usa DNS por padrão: envia uma consulta A para
`example.test` (ajustável com `--domain`) à porta informada. O operador deve
selecionar um serviço DNS autorizado. `--protocol echo` envia um nonce de
16 bytes a um servidor echo controlado e confirma somente resposta idêntica.
Essa opção não serve para testar arbitrariamente outros protocolos UDP.

Há uma única troca UDP, sem retransmissões. Uma resposta DNS correlacionada,
mesmo NXDOMAIN/REFUSED ou truncada, confirma resposta do protocolo UDP; o
RCODE e o indicador de truncamento são exibidos. Não há fallback TCP nesse
comando, pois isso não confirmaria uma resposta UDP. Timeout, ICMP de recusa,
erro de transporte e conteúdo echo inesperado são `inconclusive`, com motivo.
Não se deduz que uma porta está aberta ou fechada a partir do silêncio.

## DNS

`protocols dns DOMINIO` consulta A, AAAA, CNAME, MX e TXT; `--type` seleciona
um subconjunto sem repetições. `--server IP` e `--port` permitem um resolvedor
local autorizado. Sem `--server`, usa apenas o primeiro IP do resolvedor
configurado no sistema, sem descoberta adicional, lista de tentativas ou
sufixos de busca. A medição é o tempo da consulta ao resolvedor, não o tempo
interno exclusivo de uma recursão ou de um servidor autoritativo.

O produto usa `dnspython` para construir, correlacionar e interpretar as
mensagens. Cada tipo envia uma consulta UDP; uma resposta truncada permite
um único fallback TCP com o tempo restante. São no máximo cinco consultas
UDP e cinco fallbacks TCP por invocação DNS. A resolução de hosts dos outros
comandos usa apenas A e AAAA, portanto até duas consultas e dois fallbacks.
O orçamento de tempo é compartilhado; não há retries explícitos.

As respostas são limitadas pelo transporte DNS a 65535 bytes e a saída por
tipo contém até 32 registros, com valor textual de até 4096 caracteres e flag
de limitação. Valores MX incluem preferência e exchange; TXT preserva a
representação textual do DNS. O comando mostra TTL, registros, tempo e RCODE.
`no_data`, `nxdomain`, `servfail`, `refused`, `timeout` e `error` são distintos.
A ausência de CNAME, MX ou TXT não invalida uma resposta A válida.

A resolução não reproduz todas as regras NSS, mDNS ou o arquivo hosts do
sistema. IPs literais dispensam DNS; `localhost` é tratado explicitamente
como `127.0.0.1`. Outros nomes exigem DNS. Não são usados DoH/DoT nem são
configurados resolvedores do sistema. A autorização do resolver inclui o
tráfego recursivo normal que ele pode gerar.

## HTTP e TLS

`protocols http URL` envia um GET HTTP/1.1 com `Connection: close` e
`Accept-Encoding: identity`. Retorna código HTTP, tempo até cabeçalhos,
tempo até finalizar a amostra, tamanho amostrado e limitação do corpo. Não
imprime o corpo. A amostra padrão é 4096 bytes, ajustável com `--max-bytes`
entre 1 e 65536; no máximo um byte adicional é lido para detectar truncamento
da amostra. O buffer pode antecipar bytes de rede dentro de um teto separado
de 16 KiB + limite do corpo + 4097 bytes. Não há descompressão de conteúdo.

Cabeçalhos têm limite cumulativo de 16 KiB, inclusive respostas intermediárias
e metadados de chunking lidos como linhas. São expostos apenas Content-Type,
Content-Length, Content-Encoding, Cache-Control, Location, Server e
Strict-Transport-Security, com valores limitados a 2048 caracteres.
Se o corpo falhar depois de receber cabeçalhos válidos, o código HTTP é
preservado e a falha da leitura é indicada. `body_incomplete` também marca
EOF antecipado em corpos com Content-Length conhecido.
Set-Cookie e cabeçalhos de autenticação não são publicados. Presença de um
cabeçalho isolado não comprova segurança nem funcionamento da aplicação.
Respostas 3xx com Location são marcadas como redirecionamento, sem acessar o
destino anunciado. Um 4xx/5xx é uma resposta HTTP, não uma falha comprovada
de DNS, TCP ou TLS. O corpo limitado pode não representar a página completa.

HTTPS e `protocols tls HOST` usam `ssl.create_default_context()`, a cadeia de
confiança padrão, validação de datas e hostname. A configuração do NetAtlas
nunca desativa essa validação e não tenta novamente em modo inseguro. Um
certificado de laboratório deve ser confiável pelo trust store utilizado;
um certificado autoassinado não confiável deve falhar. Não há opção `--insecure`.

TLS retorna versão negociada, not-before/not-after e dias até expiração
somente após handshake validado. Em falha de certificado, exibe código e
mensagem de verificação e impede envio HTTP. Os flags de verificação falsos
significam que o handshake não foi validado; não afirmam que cada propriedade
falhou individualmente. Validação normal do trust store não inclui uma
garantia de consulta online de revogação.

## Diagnóstico integrado

`diagnostics web URL` reúne cinco etapas: DNS, conectividade ICMP, TCP,
TLS (ou `not_applicable` em HTTP simples) e HTTP. Uma etapa dependente não
executada fica `skipped`; não recebe um resultado inventado. Por exemplo,
ICMP sem resposta pode coexistir com HTTP 200; falha de certificado pode
coexistir com TCP aceito; NXDOMAIN impede a conexão a um destino ainda não
resolvido. A lista `possible_causes` apresenta hipóteses ligadas à evidência,
sem classificar uma causa única ou afirmar que o dispositivo está desligado.

## Fundamentos

Um **socket** é o ponto de comunicação que a aplicação usa com o sistema
operacional. IP identifica um destino de rede e **porta** identifica um ponto
de serviço de transporte. Na arquitetura **cliente-servidor**, o servidor
escuta e o cliente inicia uma troca. TCP e UDP têm espaços de portas próprios.

**TCP** oferece fluxo de bytes ordenado e confiável. O **three-way handshake**
inicia a sessão com SYN, SYN+ACK e ACK. Números de sequência identificam posições
no fluxo; **ACKs** confirmam os bytes recebidos. Perda pode causar retransmissão.
TCP não preserva fronteiras das chamadas `send`; a aplicação define seu próprio
enquadramento. **Controle de fluxo** respeita a janela anunciada pelo receptor;
**controle de congestionamento** ajusta o envio segundo sinais do caminho.
Esses mecanismos são distintos e não são medidos diretamente pelo tempo de
uma única conexão. **UDP** preserva datagramas e não oferece handshake,
ordenação, ACK ou retransmissão pelo transporte; o protocolo da aplicação
precisa definir o que constitui uma resposta e como lidar com perda.

**DNS** relaciona nomes a dados: A/AAAA indicam IPs, CNAME um alias, MX destinos
de correio e TXT texto. DNS pode usar UDP ou TCP; uma consulta sem resposta
é diferente de uma resposta negativa. **HTTP** define requisições, status,
cabeçalhos e corpos; um redirecionamento indica outro recurso. **HTTPS** é
HTTP sobre **TLS**, que negocia uma sessão e autentica o servidor por certificado
e hostname. Concluir TCP não comprova que TLS ou HTTP também funcionarão.

## Experimentos locais e captura do handshake

O laboratório `labs/socket_client_server.py` usa apenas `127.0.0.1`, uma porta
não privilegiada, payload sintético, um cliente e timeouts. Em dois terminais:

```bash
python labs/socket_client_server.py server tcp --port 8765
python labs/socket_client_server.py client tcp --port 8765
```

Repita com `udp` para comparar as trocas. No TCP, uma quebra de linha delimita
a mensagem e o servidor acumula leituras, pois o fluxo pode ser fragmentado.
No UDP, uma chamada recebe um datagrama. Esses experimentos são manuais,
separados dos checks automatizados que proíbem tráfego.

Em um terceiro terminal autorizado, inicie antes do cliente uma captura
controlada de loopback com `tcpdump -i lo -nn -c 8 'tcp port 8765 and host 127.0.0.1'`
ou capture `lo` no Wireshark com filtro `tcp.port == 8765`. Use apenas as
permissões necessárias da ferramenta de captura. Observe SYN (`[S]`),
SYN+ACK (`[S.]`) e ACK (`[.]`) antes do payload. A captura deve distinguir
esses ACKs dos ACKs de dados e de fechamento posteriores. A captura UDP não
terá esse handshake. O laboratório não instala permissões nem grava PCAPs.
Não publique capturas reais ou dados de serviços externos no repositório.

Na implementação desta etapa, uma captura **sintética**, construída offline
fora do repositório, foi decodificada com `tcpdump -nn -tt -S -r`. A sequência
abaixo demonstra os flags e a confirmação do SYN, que consome um número de
sequência; não é evidência de uma sessão real ou de interoperabilidade:

```text
0.000000 IP 127.0.0.1.50000 > 127.0.0.1.8765: Flags [S], seq 1000, win 65535, length 0
0.001000 IP 127.0.0.1.8765 > 127.0.0.1.50000: Flags [S.], seq 5000, ack 1001, win 65535, length 0
0.002000 IP 127.0.0.1.50000 > 127.0.0.1.8765: Flags [.], ack 5001, win 65535, length 0
```

## Evidências e limitações

Os testes usam respostas DNS construídas por dnspython, sockets simulados e
certificados representados por fixtures; sockets reais e resolução do sistema
são bloqueados pelo pytest. Cobrem regressão, correlação UDP, erros DNS,
TCP recusado/timeout, TLS inválido, headers, chunking, slow response e separação
das etapas. Isso valida o comportamento do código, mas não substitui um teste
de interoperabilidade e captura em laboratório autorizado. Resultados reais
executados e limitações estão registrados em [development.md](development.md).

Referências: [Socket Python](https://docs.python.org/3.12/library/socket.html),
[ssl Python](https://docs.python.org/3.12/library/ssl.html),
[dnspython](https://dnspython.readthedocs.io/en/stable/).
