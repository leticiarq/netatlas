"""Technical synonym groups (Portuguese, English, acronyms) for query expansion.

Terms are stored without accents, as the FTS5 tokenizer removes diacritics.
Portuguese variants follow the vocabulary of the Brazilian translation of
Kurose & Ross and of the NetAtlas articles (e.g. "tabela de repasse",
"apresentação de três vias", "vazão"). Each group is one concept.
"""

from __future__ import annotations

GROUPS: tuple[tuple[str, ...], ...] = (
    ("controle de fluxo", "flow control", "janela de recepcao", "rwnd"),
    (
        "controle de congestionamento",
        "congestion control",
        "congestionamento",
        "janela de congestionamento",
        "cwnd",
    ),
    ("partida lenta", "slow start"),
    ("prevencao de congestionamento", "congestion avoidance", "aimd"),
    ("recuperacao rapida", "fast recovery", "retransmissao rapida"),
    (
        "three-way handshake",
        "apresentacao de tres vias",
        "handshake de tres vias",
        "aperto de mao",
        "handshake",
    ),
    ("retransmissao", "retransmission", "temporizador", "timeout"),
    (
        "janela deslizante",
        "sliding window",
        "go-back-n",
        "repeticao seletiva",
        "selective repeat",
    ),
    ("transferencia confiavel de dados", "reliable data transfer", "rdt"),
    ("comutacao de pacotes", "packet switching", "armazena e reenvia"),
    ("comutacao de circuitos", "circuit switching"),
    ("encapsulamento", "encapsulation", "pilha de protocolos"),
    ("modelo osi", "osi", "sete camadas"),
    ("tcp/ip", "pilha da internet", "camadas da internet"),
    ("tcp", "transmission control protocol"),
    ("udp", "user datagram protocol"),
    ("dns", "sistema de nomes de dominio", "domain name system"),
    ("dhcp", "configuracao dinamica de hospedeiro", "dynamic host configuration"),
    ("arp", "resolucao de enderecos", "address resolution protocol"),
    ("nat", "traducao de enderecos de rede", "network address translation"),
    ("cidr", "roteamento interdominio sem classes", "classless interdomain routing"),
    ("sub-rede", "subnet", "mascara de sub-rede", "subnetting", "prefixo"),
    ("icmp", "mensagens de controle da internet", "ping"),
    (
        "tabela de roteamento",
        "tabela de repasse",
        "forwarding table",
        "routing table",
        "repasse",
    ),
    ("roteador", "router"),
    ("comutador", "switch", "comutadores de camada de enlace"),
    ("vlan", "lan virtual", "rede local virtual", "virtual lan"),
    ("dijkstra", "estado de enlace", "link-state", "link state"),
    ("bellman-ford", "vetor de distancias", "distance vector", "distance-vector"),
    ("latencia", "atraso", "delay", "atraso nodal", "atraso de fila"),
    ("throughput", "vazao"),
    ("perda de pacotes", "packet loss", "pacotes perdidos"),
    ("jitter", "variacao de atraso"),
    ("tls", "ssl", "camada de sockets seguros", "transport layer security"),
    ("http", "hypertext transfer protocol", "protocolo de transferencia de hipertexto"),
    ("ipv4", "protocolo da internet versao 4"),
    ("ipv6", "protocolo da internet versao 6"),
    ("ethernet", "802.3", "lan ethernet"),
    ("wi-fi", "802.11", "lan sem fio", "wireless lan"),
    ("hospedeiro", "host", "sistema final"),
    ("enlace", "link", "camada de enlace"),
    ("quadro", "frame"),
    ("datagrama", "datagram"),
    ("segmento", "segment"),
    ("criptografia", "cryptography", "cifra"),
    ("firewall", "filtro de pacotes"),
    ("multiplexacao", "multiplexing", "demultiplexacao", "porta"),
)

STOPWORDS = frozenset(
    """
    o a os as um uma uns umas de do da dos das em no na nos nas num numa por pelo
    pela pelos pelas para pra com sem e ou que qual quais quem como quando onde
    porque se ser sao foi era esta este estes estas isto isso esse essa esses
    essas aquele aquela entre sobre ao aos me te lhe nos voce voces pode podem
    posso existe existem algum alguma alguns algumas todo toda todos todas
    sempre nunca ja nao sim ter tem tenho ha mais menos muito muita pouco
    diferenca diferencas funciona funcionam funcionamento significa significado
    explique explica explicar explicacao defina definicao exemplo exemplos
    serve servem usado usada usados usadas utiliza utilizado utilizada
    acontece fazer faz feito sua seu suas seus meu minha finalidade finalidades
    objetivo objetivos proposito the of and or what is purpose
    are how does do why which between difference
    """.split()
)
