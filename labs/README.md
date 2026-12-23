# Labs educacionais

Coloque aqui experimentos pequenos que ensinem um conceito de redes. Labs não fazem parte do pacote instalável `netatlas`, não devem ser importados pelo produto e devem explicar pré-requisitos, entradas, resultados e limites de segurança.

Use dados sintéticos ou ambientes próprios/autorizados. Não inclua credenciais, PCAPs reais identificáveis ou instruções para sondar terceiros.

## Amostragem e capacidade

Execute `python labs/signals.py`. O programa imprime oito amostras de uma senoide
de 1 kHz a 1,5 kHz e 2,5 kHz. A primeira frequência de amostragem está abaixo
do limite de Nyquist de 2 kHz e produz aliasing; a segunda está acima. Em seguida,
calcula limites ideais para um canal de 3 kHz com quatro níveis de sinal
(`2 B log2 M`, Nyquist) e relação sinal ruído linear de 100
(`B log2(1 + SNR)`, Shannon). Por fim, mostra uma codificação NRZ-L de oito bits,
com `1` representado por +1 e `0` por -1. Esses limites e sinais são modelos
didáticos; o experimento não mede uma rede nem inclui ruído, overhead ou
codificação física real.

## Switch e CRC

Execute `python labs/switch_crc.py`. O programa simula três portas, aprende
MACs de origem, replica um quadro com destino desconhecido às demais portas e
depois encaminha unicast conhecido apenas à porta aprendida. Também calcula
CRC-32 de uma carga sintética e mostra que a alteração de um bit muda o valor.
O exemplo omite VLANs, envelhecimento da tabela MAC e campos completos do
quadro Ethernet; não abre interfaces nem captura tráfego.

## Endereçamento e caminhos mínimos

Execute `python labs/routing_algorithms.py` para uma máscara IPv4 calculada com
AND e shifts e um grafo de quatro nós com Dijkstra e Bellman-Ford. O nó isolado
permanece inalcançável; A alcança C via B com custo 3. Não há entradas externas,
dependências extras ou tráfego. Veja [o guia M03](../docs/addressing-routing.md)
para a relação com OSPF, RIP e as diferenças conceituais do BGP.

## Cliente-servidor TCP e UDP

Execute `python labs/socket_client_server.py server tcp` em um terminal e
`python labs/socket_client_server.py client tcp` em outro; repita com `udp`.
O script usa apenas loopback IPv4, a porta 8765 (ajustável com `--port`), um
payload sintético, uma troca e timeouts. Não exige privilégios administrativos.
O TCP acumula o fluxo até uma quebra de linha; o UDP preserva um datagrama.
O [guia M04](../docs/protocols.md) descreve como observar SYN/SYN+ACK/ACK com
tcpdump ou Wireshark durante esse laboratório. A execução manual gera tráfego
local e fica fora dos checks automatizados do repositório.

## Cabeçalhos de pacotes (M05)

`python labs/packet_headers.py /tmp/netatlas-synthetic.pcap` cria exclusivamente
um frame sintético Ethernet/IPv4/TCP SYN, com checksums válidos e sem sockets.
O destino deve ser novo (não sobrescreve arquivos). A interpretação byte a byte
e comparação offline estão em [Packet Analysis](../docs/packet-analysis.md).

## Monitoramento e controles de rede (M06)

`python labs/network_controls.py` demonstra VLAN, PAT, matriz de acesso e
escalonamento de filas com dados sintéticos, sem sockets ou configuração do
sistema. É um exemplo didático finito, sem medições reais e sem firewall próprio.
Consulte [o guia M06](../docs/monitoring-security.md).
