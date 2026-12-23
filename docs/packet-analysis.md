# Packet Analysis — M05

Análise offline sem sockets e sem dependências novas. O parser usa `struct` e
`ipaddress`, com formatos e limites explícitos; Scapy não é necessário para este
subconjunto. Não há remontagem nem execução de dissectors de terceiros.

```bash
netatlas packets interfaces
netatlas packets analyze exemplo.pcap --protocol TCP --host 192.0.2.1 --port 80
netatlas packets statistics exemplo.pcap --count 1000 > estatisticas.json
netatlas packets capture --interface eth0 --authorized --duration 5 --count 100
```

Todos os comandos exportam JSON no stdout; redirecione para arquivo privado.
IP/MAC e padrões de comunicação também são dados potencialmente identificáveis.
Filtros são combinados com AND, aplicados após o limite de leitura; `examined`
conta registros examinados e `limited` indica registros não analisados. A cauda
após esse limite não é validada. Não há filtro BPF arbitrário na CLI.

## Segurança e captura

A aplicação recusa captura como root. Somente o executável de captura separado
`tcpdump` deve ter permissões concedidas pelo administrador, conforme a política
do sistema (por exemplo, helper dedicado com acesso de grupo e CAP_NET_RAW).
Não conceda capabilities ao interpretador Python nem use sudo na aplicação.
A configuração de privilégios não é realizada pelo NetAtlas. A lista de
interfaces indica existência local, não comprova autorização ou capacidade.

A captura não envia sondas, desativa modo promíscuo, tem prazo de 0.1–60 s e
contagem de 1–10000. O filtro fixo aceita apenas SYN TCP IPv4, sem fragmentos,
sem opções IP/TCP e com comprimento IP exatamente 40. Snaplen 54 retém somente
Ethernet + IP + TCP. Não se capturam payloads, nomes DNS ou credenciais.
Cabeçalhos passam por arquivo temporário anônimo privado, fechado ao terminar:
no máximo aproximadamente 700024 bytes, sem PCAP persistente. O processo é
terminado no prazo, com mais até 2 s para encerramento antes de kill.

Essa escolha reduz muito a cobertura da captura: estatísticas ao vivo descrevem
somente os SYN admitidos, não o tráfego total. SYN com opções, IPv6, ARP, DNS e
UDP são analisáveis via PCAP fornecido pelo operador, mas não coletados pelo
helper. Não se oferece modo de captura de payload nesta etapa.

## Importação e interpretação

Somente PCAP clássico 2.4 Ethernet, big/little endian, micro/nanossegundos.
PCAPNG, VLAN, Linux cooked, túneis e extensões IPv6 não são decodificados.
Limites: arquivo de 64 MiB, snaplen de 65535 e 10000 registros; padrão 1000.
Comprimentos de registro, timestamp e truncamento físico são validados.
Cabeçalhos incompletos/inválidos marcam `malformed`; `truncated` indica snaplen
menor que tamanho original. Campos de protocolos desconhecidos não são inferidos.
Fragmentos IPv4 posteriores não são interpretados como transporte. Checksums
não são validados, inclusive porque offload pode alterá-los em capturas locais.
DNS é identificado pela porta 53 e cabeçalho mínimo; isso não prova que um serviço
seja DNS. Somente contagens/flags DNS são expostas, nunca nomes ou respostas.
Nenhum payload, opção TCP, texto ou bytes brutos é incluído no JSON.

Fluxos são bidirecionais, definidos pelo protocolo de transporte e par de
endpoints IP/porta ordenados. Não há separação por sessão ou timeout, nem
remontagem TCP ou DNS sobre TCP: só o primeiro cabeçalho contíguo é observado.
Estatísticas por protocolo contam cada camada: um pacote pode contar em Ethernet,
IPv4 e TCP; não some as camadas como se fossem pacotes distintos. Bytes usam
comprimento original informado pelo PCAP, não throughput útil. A taxa usa o
intervalo entre timestamps extremos dos pacotes filtrados; amostra única gera
`null`. Inclui malformados e não estima perdas, retransmissões ou overhead físico.

## Conceitos e interpretação manual

Encapsular adiciona cabeçalhos a cada camada; desencapsular lê esses cabeçalhos
para encontrar a próxima camada. No OSI, Ethernet corresponde ao enlace (2), IP
à rede (3), TCP/UDP ao transporte (4), DNS à aplicação (7). No TCP/IP, agrupamos
em acesso à rede, internet, transporte e aplicação. Frame é a unidade Ethernet;
pacote é a unidade IP; segmento TCP e datagrama UDP carregam os dados superiores.
Payload é relativo à camada: o segmento TCP inteiro é payload do IP.

Execute `python labs/packet_headers.py /tmp/netatlas-synthetic.pcap`. Esse exemplo
usa somente MACs locais artificiais e endereços de documentação. Nos bytes:

- 0–5: MAC destino; 6–11: MAC origem; 12–13: `0800` (IPv4).
- 14: `45`: versão 4 e IHL 5 × 4 = 20 bytes.
- 16–17: `0028`: comprimento IP 40; 22: `40`: TTL 64; 23: `06`: TCP.
- 26–29: `c0000201`: 192.0.2.1; 30–33: destino 192.0.2.2.
- 34–35: `3039`: porta 12345; 36–37: `0050`: porta 80.
- 46: `50`: cabeçalho TCP 20 bytes; 47: `02`: flag SYN.

SYN inicia comunicação, ACK confirma recebimento, FIN fecha ordenadamente,
RST aborta, PSH solicita entrega, URG indica urgência, ECE/CWR sinalizam congestão
e NS é um bit histórico. Uma observação isolada de flags não prova uma sessão.

Em redes comutadas, uma porta normalmente vê seu próprio unicast, broadcast e
parte do multicast; modo promíscuo não obriga o switch a entregar tráfego alheio.
Espelhamento/TAP exige autorização e planejamento de volume e privacidade.

## Conferência offline

```bash
tcpdump -nn -vvv -r /tmp/netatlas-synthetic.pcap
netatlas packets analyze /tmp/netatlas-synthetic.pcap
# Com Wireshark instalado: abrir o mesmo arquivo, sem iniciar captura.
```

Compare MACs, IPs, portas, SYN, sequência 1, TTL 64, comprimento IP 40 e frame 54.
Wireshark pode mostrar sequência relativa 0; desative sequência relativa para
comparar o valor bruto 1. `tcpdump` mostra comprimento do payload TCP 0.
Os resultados reais de execução e limitações constam em `development.md`.
