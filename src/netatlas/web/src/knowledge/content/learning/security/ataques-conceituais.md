---
title: Ataques de rede em nível conceitual — spoofing, interceptação e negação de serviço
summary: Como funcionam, em nível conceitual, falsificação de identidade, interceptação (man-in-the-middle), negação de serviço distribuída, reflexão e amplificação — e as defesas correspondentes.
order: 8
level: Intermediário
keywords:
  [
    ataque,
    attack,
    spoofing,
    falsificação,
    ip spoofing,
    arp spoofing,
    dns spoofing,
    man-in-the-middle,
    mitm,
    interceptação,
    dos,
    ddos,
    negação de serviço,
    denial of service,
    reflexão,
    amplificação,
    amplification,
    syn flood,
    botnet,
    phishing,
    varredura,
    reconhecimento,
  ]
protocols: [arp, dns, tcp, udp, ipv4, tls]
labs: [arp, firewall, tls]
tools: [security, alerts]
refs: [rfc4732, rfc4987, cartilha-certbr, nist-800-94, kurose]
---

## Objetivo deste conteúdo

Entender como ataques funcionam é necessário para defender redes. Este conteúdo descreve mecanismos **em nível conceitual**, junto com as defesas. Nada aqui deve ser praticado fora de ambientes próprios e autorizados — e o NetAtlas não executa ataques.

## Reconhecimento

Antes de atacar, adversários coletam informações: quais endereços respondem, que portas estão abertas, que versões de software rodam, que nomes existem no DNS. As mesmas técnicas são usadas legitimamente por administradores para inventário e auditoria — a diferença é a **autorização**.

Defesas: reduzir a superfície exposta, não divulgar versões desnecessariamente, monitorar varreduras.

## Falsificação (spoofing)

Fingir ser outra entidade, explorando protocolos que não autenticam a origem.

| Tipo            | Mecanismo                                                | Defesa                                                                |
| --------------- | -------------------------------------------------------- | --------------------------------------------------------------------- |
| IP spoofing     | Enviar pacotes com endereço de origem falso              | Filtragem de origem na borda dos provedores; protocolos com handshake |
| ARP spoofing    | Anunciar que o IP do gateway pertence ao MAC do atacante | Inspeção dinâmica de ARP; segmentação; criptografia fim a fim         |
| DNS spoofing    | Fazer um resolvedor aceitar respostas falsas             | Identificadores e portas aleatórios; DNSSEC                           |
| E-mail spoofing | Usar remetente falso                                     | SPF, DKIM e DMARC                                                     |

Com IP spoofing, o atacante normalmente **não recebe as respostas** (elas vão ao endereço falsificado). Isso torna difícil completar um handshake TCP, mas é suficiente para ataques de inundação e reflexão por UDP.

## Interceptação (man-in-the-middle)

O atacante se posiciona entre as vítimas e pode ler, alterar ou injetar mensagens. Formas de chegar a essa posição: ARP spoofing na rede local, ponto de acesso Wi-Fi falso, servidor DHCP falso indicando outro gateway ou DNS, desvio de rotas.

A defesa decisiva é a **criptografia autenticada fim a fim**: com TLS e verificação correta de certificado, o intermediário pode desviar o tráfego, mas não consegue lê-lo nem alterá-lo sem ser detectado. Por isso **nunca se deve ignorar alertas de certificado**.

::: lab tls

## Negação de serviço (DoS e DDoS)

O objetivo é esgotar algum recurso para tornar o serviço indisponível:

| Recurso esgotado  | Exemplo conceitual                              | Defesa                                       |
| ----------------- | ----------------------------------------------- | -------------------------------------------- |
| Banda             | Volume de tráfego maior que o enlace            | Capacidade extra, filtragem no provedor, CDN |
| Estado de conexão | Inundação de SYN deixando conexões meio abertas | SYN cookies, limites por origem              |
| Processamento     | Requisições caras para a aplicação              | Limitação de taxa, cache                     |

No **DDoS**, o tráfego vem de muitas origens ao mesmo tempo — frequentemente uma **botnet** de dispositivos comprometidos, como câmeras e roteadores com senha padrão.

### Reflexão e amplificação

O atacante envia requisições pequenas com o **IP da vítima como origem** a servidores que respondem com mensagens grandes (alguns serviços UDP mal configurados, como resolvedores DNS abertos). Os servidores, sem saber, inundam a vítima. O **fator de amplificação** é a razão entre o tamanho da resposta e o da requisição.

Defesas: não manter serviços abertos que respondam a qualquer origem, filtragem de origem nos provedores, limitação de taxa de respostas.

## Engenharia social

Muitos incidentes começam com **phishing**: mensagens que induzem a pessoa a entregar credenciais ou executar algo. Defesas técnicas (filtros de e-mail, autenticação de remetente, múltiplos fatores) se combinam com educação dos usuários.

## O que este conteúdo não é

Um serviço que responde ou uma porta aberta **não** caracterizam vulnerabilidade, e um host que não responde a ICMP **não** está necessariamente desligado. Conclusões de segurança exigem evidência, contexto e autorização.

## Aplicação no NetAtlas

**Segurança** verifica certificados — a principal defesa contra interceptação. **Alertas** mostra eventos como dispositivos novos e condições de monitoramento, que podem ser o primeiro sinal de algo anormal, sempre a confirmar.

## Perguntas de revisão

Q: Por que o IP spoofing é mais usado em ataques por UDP do que por TCP?
A: Porque o atacante não recebe as respostas e, sem elas, não completa o handshake TCP; o UDP não exige handshake.

Q: Qual defesa impede que um intermediário leia o tráfego mesmo depois de desviá-lo?
A: Criptografia autenticada fim a fim, como TLS com verificação correta de certificado.

Q: O que é um ataque de amplificação?
A: Usar servidores de terceiros que respondem com mensagens grandes a requisições pequenas, falsificando a origem para que as respostas inundem a vítima.
