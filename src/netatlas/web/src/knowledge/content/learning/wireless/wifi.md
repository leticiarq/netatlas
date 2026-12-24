---
title: Wi-Fi e IEEE 802.11 — pontos de acesso, SSID, associação e roaming
summary: Como funcionam as redes Wi-Fi — padrões 802.11, ponto de acesso e BSS, SSID, associação, quadros com três endereços, CSMA/CA e roaming — e os limites reais de velocidade.
order: 1
level: Iniciante
keywords:
  [
    wi-fi,
    wifi,
    ieee 802.11,
    wlan,
    access point,
    ponto de acesso,
    ap,
    ssid,
    bssid,
    bss,
    ess,
    associação,
    association,
    beacon,
    roaming,
    csma/ca,
    wi-fi 6,
    wi-fi 7,
    802.11ax,
    802.11be,
    mesh,
  ]
protocols: [ethernet, dhcp, arp]
labs: [physical]
tools: [dashboard, latency]
refs: [ieee-80211, kurose, netacad-essentials, wifi-security]
---

## Definição

**Wi-Fi** é o nome comercial das redes locais sem fio baseadas nos padrões **IEEE 802.11**, certificadas pela Wi-Fi Alliance. O padrão define a camada física (rádio) e a subcamada de acesso ao meio; acima dela, a rede é uma LAN comum, normalmente integrada à Ethernet cabeada.

## Componentes

| Termo                | Significado                                         |
| -------------------- | --------------------------------------------------- |
| Estação (STA)        | Dispositivo cliente com rádio Wi-Fi                 |
| Ponto de acesso (AP) | Ponte entre o rádio e a rede cabeada                |
| BSS                  | Um AP e as estações associadas a ele                |
| BSSID                | Identificador do BSS, em geral o MAC do rádio do AP |
| SSID                 | Nome da rede, exibido ao usuário                    |
| ESS                  | Vários APs com o mesmo SSID formando uma rede única |

Também existe o modo **ad hoc**, em que estações se comunicam sem AP, pouco usado.

## Como um dispositivo entra na rede

1. **Descoberta:** o AP transmite **beacons** periódicos com SSID e capacidades (escaneamento passivo), ou a estação envia **probe requests** (ativo).
2. **Autenticação e associação:** a estação escolhe um AP e se associa a ele.
3. **Segurança:** com WPA2 ou WPA3, ocorre a autenticação (senha ou credencial corporativa) e a negociação das chaves de cifragem.
4. **Configuração IP:** a estação faz DHCP como em qualquer LAN.

Uma estação "conectada ao Wi-Fi" sem endereço IP válido passou pelas etapas 1 a 3 e falhou na 4.

## Quadros 802.11

O quadro 802.11 tem até quatro campos de endereço. Num quadro de estação para a rede cabeada, há três relevantes: o **AP** (receptor no rádio), a **estação** (origem) e o **destino final** na LAN (por exemplo, o roteador). O AP converte o quadro para Ethernet ao repassá-lo ao cabo. Por isso, para o roteador, o cliente Wi-Fi parece apenas mais um host Ethernet.

## Acesso ao meio

O ar é um meio compartilhado e half-duplex: num mesmo canal, só um transmite de cada vez. O 802.11 usa **CSMA/CA** com confirmação (ACK) de cada quadro unicast. Ver [Acesso ao meio](#learning/data-link/acesso-ao-meio).

Consequência prática: a capacidade de um AP é dividida entre todos os clientes do canal, e um cliente lento (longe, com modulação robusta) ocupa o meio por mais tempo, reduzindo a vazão de todos.

## Gerações

| Nome comercial | Padrão   | Faixas              | Novidades marcantes                                         |
| -------------- | -------- | ------------------- | ----------------------------------------------------------- |
| Wi-Fi 4        | 802.11n  | 2,4 e 5 GHz         | MIMO, canais de 40 MHz                                      |
| Wi-Fi 5        | 802.11ac | 5 GHz               | Canais de até 160 MHz, MU-MIMO no downlink                  |
| Wi-Fi 6 / 6E   | 802.11ax | 2,4, 5 e 6 GHz (6E) | OFDMA, eficiência com muitos clientes                       |
| Wi-Fi 7        | 802.11be | 2,4, 5 e 6 GHz      | Canais de 320 MHz, operação em várias faixas ao mesmo tempo |

As taxas máximas anunciadas são teóricas, somando fluxos e canais que raramente estão todos disponíveis. A vazão real costuma ser uma fração disso.

## Roaming

Num ESS com vários APs, a estação decide quando trocar de AP — normalmente quando o sinal do atual cai. Como o SSID e a rede IP são os mesmos, as conexões podem continuar, mas a troca pode causar breve interrupção. Padrões complementares do 802.11 aceleram a troca e ajudam a estação a escolher melhor.

Redes **mesh** domésticas usam vários nós que se interligam por rádio; cada salto sem fio pode reduzir a vazão disponível.

## Relação com cibersegurança

O sinal ultrapassa paredes; qualquer pessoa ao alcance recebe os quadros. Sem cifragem, todo o tráfego fica exposto. Redes abertas também permitem pontos de acesso falsos com o mesmo SSID. Ver [Segurança em redes Wi-Fi](#learning/wireless/seguranca-wifi).

## Aplicação no NetAtlas

O NetAtlas não analisa rádio Wi-Fi. Para avaliar a qualidade da conexão sem fio, use **Latência e perda** até o gateway local (se estiver autorizado): perdas e jitter altos no primeiro salto apontam para o enlace sem fio. O **Painel** lista as interfaces locais do servidor.

## Perguntas de revisão

Q: Qual a diferença entre SSID e BSSID?
A: O SSID é o nome da rede; o BSSID identifica um AP específico, em geral pelo MAC do seu rádio.

Q: Por que um cliente lento reduz a vazão dos outros no mesmo AP?
A: Porque o meio é compartilhado e ele ocupa o canal por mais tempo para enviar a mesma quantidade de dados.

Q: Um dispositivo associado ao Wi-Fi com endereço 169.254.x.x falhou em que etapa?
A: Na configuração IP, pois não obteve resposta do DHCP.
