# Diagnóstico de redes (M02)

## Uso e autorização

Linux é a plataforma suportada nesta etapa. `interfaces` e `gateway` leem apenas
o estado local; `diagnostics rates` amostra contadores locais. `ping`,
`performance` e `throughput` exigem `--authorized`: use somente destinos próprios
ou com autorização explícita. Esse sinalizador registra a decisão do operador;
o programa não consegue verificar a titularidade do destino.

```bash
netatlas interfaces
netatlas gateway
netatlas diagnostics rates --duration 1
netatlas diagnostics ping HOST_AUTORIZADO --authorized --count 4
netatlas diagnostics performance HOST_AUTORIZADO --authorized
netatlas diagnostics throughput SERVIDOR_IPERF_AUTORIZADO --authorized --port 5201
```

Os comandos imprimem JSON. `ip` é usado para endereços e rotas, `ping`
para ICMP e `iperf3` apenas para throughput. A indisponibilidade dessas ferramentas
é tratada conforme o comando; nenhuma requer privilégio administrativo adicional
quando instalada e configurada normalmente. A execução de `iperf3` requer um servidor
sob controle ou autorização do operador. Não há descoberta de dispositivos.

## Campos e metodologia

`interfaces` usa `ip -j address show` para IPv4/IPv6 e seus prefixos. Se `ip`
não puder consultar netlink, as listas de endereços ficam vazias e
`address_status` informa `unavailable`; vazio com `available` significa que
nenhum endereço foi informado. O diretório
`/sys/class/net` fornece MAC, MTU, estado, velocidade nominal e contadores de
bytes e erros. A classificação física/virtual segue o caminho do dispositivo em
sysfs; pode ser imprecisa para interfaces compostas ou drivers específicos. Campos
ausentes aparecem como `null` ou lista vazia. A velocidade vem de `speed` em Mb/s
e pode não estar disponível, especialmente em interfaces virtuais. `gateway` lê
rotas padrão IPv4 e IPv6 com `ip -j route`, usando `/proc/net/route` e
`/proc/net/ipv6_route` se `ip` falhar; pode retornar múltiplas rotas ou
nenhuma. Rota padrão diretamente conectada pode não ter endereço de gateway.

`ping` chama o utilitário do sistema com ICMP Echo Request, no máximo 10 pacotes,
intervalo de 0,2 a 5 s, espera por resposta de 1 a 10 s e limite total para o
processo. Aceita endereço unicast ou nome DNS válido. Resolução DNS, filtros,
firewalls, políticas ICMP e permissões podem afetar o resultado. Perda é
`100 × (enviados − recebidos) / enviados`. RTT mínimo, médio e máximo são
calculados dos tempos das respostas recebidas. A **variação de atraso** é a média
das diferenças absolutas entre RTTs consecutivos recebidos, na ordem de chegada.
Ela é uma aproximação de variação de RTT, não o jitter unidirecional de uma
aplicação em tempo real. Com menos de duas respostas, o valor é `null`. Ausência
de resposta ICMP não prova que o dispositivo está desligado.

`rates` lê bytes recebidos/enviados, aguarda o intervalo pedido (0,2 a 10 s) e
divide a diferença pelo tempo real medido. Resultados são bit/s; contadores que
reiniciaram são omitidos. Essa é **utilização observada** de toda a interface no
período, inclusive tráfego de outros processos. `performance` reúne inventário,
rotas, ping e uma amostra de 1 s; essa amostra acontece depois do ping. `throughput`
usa `iperf3 -J` em TCP, com duração de 1 a 10 s, taxa alvo padrão de 10 Mb/s
(ajustável de 0,1 a 100 Mb/s com `--bitrate-mbps`) e timeout do processo.
O controle de taxa do `iperf3` é uma meta, não uma garantia rígida de teto.
Consulte a [documentação oficial do iperf3](https://software.es.net/iperf/invoking.html)
para o comportamento de `-b` em TCP.
Retorna as taxas finais de envio e recebimento informadas por `iperf3`, em bit/s. Um
servidor indisponível ou sem autorização impede esse teste. A velocidade nominal
do enlace é uma capacidade anunciada; utilização da interface e throughput TCP
fim a fim são grandezas diferentes.

## Fundamentos de rede

No modelo **OSI**, a NIC e o sinal pertencem sobretudo às camadas física e de
enlace; IP é camada de rede, TCP é transporte e a aplicação usa as camadas
superiores. No modelo **TCP/IP**, essas funções se agrupam em acesso à rede,
internet, transporte e aplicação. **Encapsulamento** acrescenta cabeçalhos a
dados da aplicação conforme atravessam transporte, IP e enlace. Uma **NIC** é o
adaptador que conecta o host ao meio. Interfaces físicas representam hardware;
virtuais podem representar loopback, túneis, bridges, VLANs ou dispositivos de
containers. **MTU** é o tamanho máximo da unidade de dados no enlace; pacotes
maiores podem exigir fragmentação ou ajuste do tamanho enviado.

**ICMP Echo Request** solicita uma resposta **Echo Reply**. **Latência** é o
tempo de trânsito; **RTT** mede ida e volta. **Jitter** é a variação de atraso ao
longo do tempo. **Perda de pacotes** indica a fração sem resposta no teste, mas
também pode decorrer de filtragem ou limitação de ICMP. **Largura de banda** é
capacidade teórica ou nominal; **throughput** é a taxa útil observada em um fluxo.
O atraso total inclui transmissão (serializar bits no enlace), propagação
(percorrer o meio), processamento (examinar e encaminhar pacotes) e fila
(aguardar recursos congestionados). Um único RTT não separa essas parcelas.

## Conferência manual em ambiente autorizado

Para comparar campos localmente, use `ip -j address show`,
`ip -4 -j route show default`, `ip -6 -j route show default` e, quando disponível,
`ethtool INTERFACE` e `ethtool -S INTERFACE`. Para comparar ICMP, execute
`ping -n -c 4 DESTINO` no mesmo destino autorizado; valores variam com o tempo.
Para throughput, compare o JSON de `iperf3 -J -c DESTINO -t 5 -b 10000000`
contra um servidor controlado. Essas comparações não são feitas pelos checks
automatizados.
