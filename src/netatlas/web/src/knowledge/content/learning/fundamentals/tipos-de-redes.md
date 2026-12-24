---
title: Tipos de redes — PAN, LAN, WLAN, MAN e WAN
summary: Classificação das redes pelo alcance e pela tecnologia, com exemplos, velocidades típicas e a diferença entre Internet, intranet e extranet.
order: 4
level: Iniciante
keywords:
  [
    lan,
    wan,
    wlan,
    pan,
    man,
    rede local,
    rede metropolitana,
    longa distância,
    intranet,
    extranet,
    alcance,
  ]
protocols: [ethernet, ipv4]
labs: [vlan, real-interfaces]
tools: [dashboard, devices]
refs: [kurose, netacad-essentials, ieee-8023, ieee-80211]
---

## Por que classificar redes

Redes de alcances diferentes enfrentam problemas diferentes. Numa sala, o atraso de propagação é desprezível e o meio pode ser compartilhado; entre continentes, o atraso de propagação domina e os enlaces custam caro. A classificação por alcance ajuda a escolher tecnologias, prever desempenho e definir quem administra cada parte.

## Classificação por alcance

| Tipo | Nome                      | Alcance típico       | Tecnologias comuns                                    | Exemplo                                  |
| ---- | ------------------------- | -------------------- | ----------------------------------------------------- | ---------------------------------------- |
| PAN  | Personal Area Network     | alguns metros        | Bluetooth, USB                                        | fone sem fio ligado ao celular           |
| LAN  | Local Area Network        | um prédio ou campus  | Ethernet, Wi-Fi                                       | rede de um escritório                    |
| WLAN | Wireless LAN              | um prédio ou campus  | Wi-Fi (IEEE 802.11)                                   | rede sem fio de uma casa                 |
| MAN  | Metropolitan Area Network | uma cidade           | fibra metropolitana, Metro Ethernet                   | rede que liga as escolas de um município |
| WAN  | Wide Area Network         | países e continentes | enlaces de operadora, MPLS, fibra submarina, satélite | ligação entre filiais de uma empresa     |

Os limites são aproximados. O que define uma LAN não é a metragem exata, e sim o fato de ela ser administrada por uma única organização e usar tecnologias de enlace local.

## LAN e WLAN

Uma **LAN** liga hosts próximos por switches Ethernet. Taxas de 1 Gbit/s até a mesa e 10 Gbit/s ou mais entre switches são comuns. A **WLAN** é a mesma ideia sem fio: pontos de acesso Wi-Fi conectam os dispositivos ao restante da LAN.

Em geral, LAN e WLAN formam uma mesma rede IP (ou várias, separadas por VLANs): o ponto de acesso funciona como uma ponte entre o rádio e o cabo.

## WAN

Uma **WAN** interliga redes distantes. A organização normalmente não é dona dos enlaces: contrata-os de operadoras. Por isso a WAN costuma ter menos largura de banda e mais atraso do que a LAN, e o custo pesa nas decisões de projeto. A própria Internet é a maior WAN existente.

## Intranet e extranet

| Termo    | Quem acessa                             | Exemplo                             |
| -------- | --------------------------------------- | ----------------------------------- |
| Internet | Qualquer pessoa                         | sites públicos                      |
| Intranet | Somente membros da organização          | portal interno de recursos humanos  |
| Extranet | Parceiros autorizados, além dos membros | portal de pedidos para fornecedores |

As três usam as mesmas tecnologias (IP, DNS, HTTP); muda a política de acesso.

## Exemplo cotidiano

Em casa, o celular conversa com o fone por uma **PAN** (Bluetooth), com o roteador por uma **WLAN** (Wi-Fi) e, através do roteador, com a **WAN** do provedor, que dá acesso à Internet.

## Relação com cibersegurança

- Redes sem fio ultrapassam as paredes; exigem autenticação e cifragem fortes (ver [Segurança em redes Wi-Fi](#learning/wireless/seguranca-wifi)).
- Separar a LAN em segmentos (VLANs ou sub-redes) limita o alcance de um incidente.
- Enlaces de WAN atravessam infraestrutura de terceiros; dados sensíveis devem trafegar cifrados, por exemplo em VPN.

## Aplicação no NetAtlas

O **Painel** lista as interfaces da máquina em que o NetAtlas roda, com estado e endereços; o nome da interface costuma indicar se é cabeada ou sem fio. **Dispositivos** lista os vizinhos da LAN observados passivamente pelo servidor, sem varredura.

## Erros comuns

- **"WLAN é uma rede diferente da LAN."** Normalmente é a mesma rede IP, apenas com acesso sem fio.
- **"WAN é sinônimo de Internet."** A Internet é uma WAN, mas empresas mantêm WANs privadas.

## Perguntas de revisão

Q: O que caracteriza uma LAN além do alcance?
A: Ser administrada por uma única organização e usar tecnologias de enlace local, como Ethernet e Wi-Fi.

Q: Por que enlaces WAN costumam ter mais atraso que enlaces LAN?
A: Porque cobrem distâncias muito maiores, e o atraso de propagação cresce com a distância.

Q: Qual a diferença entre intranet e extranet?
A: A intranet é restrita aos membros da organização; a extranet abre parte dela a parceiros externos autorizados.
