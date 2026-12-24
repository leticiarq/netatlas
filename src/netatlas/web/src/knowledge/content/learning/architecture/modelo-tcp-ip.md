---
title: Modelo TCP/IP e o modelo de cinco camadas
summary: A pilha de protocolos que a Internet realmente usa, sua correspondência com o OSI e o modelo de cinco camadas adotado por Kurose e Ross.
order: 2
level: Iniciante
keywords:
  [
    tcp/ip,
    pilha,
    stack,
    cinco camadas,
    five layers,
    kurose,
    internet protocol suite,
    camada de rede,
    camada de enlace,
    hourglass,
    ampulheta,
  ]
protocols: [ipv4, ipv6, tcp, udp, ethernet, http, dns]
labs: [osi, encapsulation]
tools: [packets]
refs: [kurose, bonaventure, rfc1122, netacad-essentials]
---

## Definição

O **modelo TCP/IP** descreve a pilha de protocolos da Internet, nomeada por seus dois protocolos centrais: **TCP** e **IP**. A RFC 1122 descreve os requisitos dos hosts em quatro camadas: aplicação, transporte, internet e enlace.

O livro de Kurose e Ross usa um modelo de **cinco camadas**, que separa a camada de enlace da camada física. Esse é o modelo seguido nesta área educacional, pois torna explícitas as diferenças entre enquadrar dados e transmitir sinais.

## Correspondência entre os modelos

| OSI (7)                         | TCP/IP (4)                | Cinco camadas (Kurose) | Protocolos típicos         |
| ------------------------------- | ------------------------- | ---------------------- | -------------------------- |
| Aplicação, Apresentação, Sessão | Aplicação                 | Aplicação              | HTTP, DNS, SMTP, SSH, TLS  |
| Transporte                      | Transporte                | Transporte             | TCP, UDP, QUIC (sobre UDP) |
| Rede                            | Internet                  | Rede                   | IPv4, IPv6, ICMP           |
| Enlace                          | Enlace (ou acesso à rede) | Enlace                 | Ethernet, Wi-Fi, PPP       |
| Física                          | Enlace (ou acesso à rede) | Física                 | par trançado, fibra, rádio |

::: diagram layers

## Responsabilidade de cada camada

- **Aplicação:** protocolos que as aplicações usam para trocar mensagens com significado para elas — páginas, e-mails, nomes.
- **Transporte:** leva mensagens entre **processos**, usando portas. O TCP oferece entrega confiável e ordenada com controle de congestionamento; o UDP oferece entrega simples, sem garantias.
- **Rede:** leva **datagramas** de um host a outro através de várias redes, com endereços IP e roteamento. Oferece serviço de **melhor esforço**: sem garantias de entrega, ordem ou prazo.
- **Enlace:** leva **quadros** entre nós vizinhos no mesmo enlace.
- **Física:** transmite os bits individuais como sinais elétricos, luminosos ou de rádio.

## A cintura fina: tudo sobre IP

A pilha TCP/IP costuma ser desenhada como uma ampulheta: muitas aplicações em cima, muitas tecnologias de enlace em baixo e **um único protocolo de rede no meio — o IP**. Qualquer aplicação funciona sobre qualquer enlace, desde que ambos falem IP. Essa "cintura fina" explica o crescimento da Internet e também a dificuldade de trocar o IP (a transição para IPv6 leva décadas).

## Serviço e protocolo

Dois conceitos que se confundem:

- **Serviço** é o que uma camada oferece à de cima — por exemplo, "entregar bytes em ordem a um processo remoto".
- **Protocolo** é como a camada cumpre esse serviço conversando com a camada par do outro lado — o formato dos segmentos TCP, as regras de retransmissão.

Uma camada pode trocar de protocolo sem mudar o serviço; por isso aplicações funcionam sobre IPv4 e IPv6 sem alteração.

## Nem tudo se encaixa perfeitamente

- **ICMP** é transportado dentro de IP, mas faz parte da camada de rede.
- **ARP** liga a camada de rede à de enlace: pergunta pelo MAC de um endereço IP.
- **TLS** fica entre transporte e aplicação.
- **QUIC** implementa funções de transporte, mas roda sobre UDP e já inclui a cifragem do TLS 1.3.
- **Protocolos de roteamento** como OSPF e BGP servem à camada de rede, mas o BGP é transportado por TCP.

Os modelos são ferramentas de raciocínio; não force cada protocolo numa caixa.

## Exemplo técnico

Ao abrir `https://www.example.com`:

| Camada     | O que acontece                                                  |
| ---------- | --------------------------------------------------------------- |
| Aplicação  | O navegador consulta o DNS e monta uma requisição HTTP          |
| (TLS)      | A requisição é cifrada                                          |
| Transporte | TCP (ou QUIC sobre UDP, no HTTP/3) entrega os bytes à porta 443 |
| Rede       | IP leva os pacotes ao endereço do servidor, roteador a roteador |
| Enlace     | Ethernet ou Wi-Fi leva cada quadro até o próximo nó             |
| Física     | Os bits viram sinais no cabo ou no ar                           |

## Relação com cibersegurança

Saber em que camada uma proteção atua evita lacunas. VPNs IPsec protegem a camada de rede; TLS protege a aplicação sobre transporte; WPA3 protege apenas o enlace sem fio — depois do ponto de acesso, os dados seguem sem essa proteção.

## Aplicação no NetAtlas

A **Análise de pacotes** mostra os protocolos de cada pacote de uma captura autorizada na ordem das camadas: Ethernet, IP, TCP ou UDP e a aplicação.

## Perguntas de revisão

Q: Qual camada do modelo de cinco camadas não aparece separada no TCP/IP da RFC 1122?
A: A física, que a RFC 1122 inclui na camada de enlace.

Q: Por que se diz que o IP é a cintura fina da Internet?
A: Porque é o único protocolo de rede comum a todas as aplicações e a todos os enlaces.

Q: O serviço do IP garante entrega?
A: Não. É um serviço de melhor esforço; garantias, quando existem, vêm do transporte ou da aplicação.
