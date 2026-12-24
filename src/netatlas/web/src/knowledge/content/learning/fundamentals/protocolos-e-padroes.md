---
title: Protocolos e padrões de comunicação
summary: O que um protocolo especifica, quem publica os padrões da Internet (IETF, IEEE, IANA) e como ler uma RFC sem se perder.
order: 9
level: Iniciante
keywords:
  [
    protocolo,
    protocol,
    padrão,
    standard,
    rfc,
    ietf,
    ieee,
    iana,
    especificação,
    interoperabilidade,
    must,
    should,
  ]
protocols: [http, tcp, ipv4, ethernet]
labs: [osi]
tools: [packets]
refs:
  [
    kurose,
    rfc-editor,
    ietf-datatracker,
    iana-ports,
    iana-protocols,
    ieee-8023,
    rfc6335,
  ]
---

## Definição

Um **protocolo** é um acordo sobre como duas ou mais entidades trocam mensagens. Ele define:

- **Sintaxe:** o formato das mensagens — campos, tamanhos, codificação.
- **Semântica:** o significado de cada campo e de cada tipo de mensagem.
- **Temporização e ordem:** quem envia primeiro, o que responder, quanto esperar antes de desistir.

Um **padrão** é um protocolo (ou conjunto deles) publicado por uma organização reconhecida, para que implementações independentes funcionem juntas — a chamada **interoperabilidade**.

## Por que padrões abertos importam

Um navegador de um fabricante conversa com um servidor de outro, que roda num sistema operacional de um terceiro, ligado a switches de um quarto fabricante. Isso só funciona porque todos implementam as mesmas especificações públicas. Padrões abertos também permitem auditoria: qualquer pessoa pode ler a especificação e verificar se uma implementação a respeita.

## Quem define o quê

| Organização                | Papel                                                     | Exemplos                                                             |
| -------------------------- | --------------------------------------------------------- | -------------------------------------------------------------------- |
| IETF                       | Padroniza os protocolos da Internet, publicados como RFCs | IP, TCP, UDP, DNS, HTTP, TLS                                         |
| IEEE                       | Padroniza tecnologias de enlace e física                  | Ethernet (802.3), Wi-Fi (802.11), VLAN (802.1Q)                      |
| IANA                       | Mantém registros de identificadores                       | números de porta, números de protocolo, blocos especiais de endereço |
| Registros regionais (RIRs) | Distribuem endereços IP e números de AS                   | LACNIC na América Latina                                             |
| W3C e WHATWG               | Padrões da Web                                            | HTML, APIs de navegador                                              |
| 3GPP                       | Padrões de redes móveis                                   | 4G, 5G                                                               |

## RFCs

**RFC** significa _Request for Comments_. Apesar do nome, uma RFC publicada não muda: correções exigem uma nova RFC que **atualiza** (_updates_) ou **torna obsoleta** (_obsoletes_) a anterior. Por isso é sempre bom consultar a página de informações da RFC no RFC Editor, que mostra se ela foi substituída. Exemplo: a especificação do TLS 1.3 publicada como RFC 8446 foi substituída pela RFC 9846.

Nem toda RFC é padrão. Há categorias:

- **Standards Track:** Proposed Standard e Internet Standard.
- **Best Current Practice (BCP):** recomendações operacionais.
- **Informational e Experimental:** documentos de referência ou experimentos.

### Palavras-chave

As RFCs usam termos com sentido preciso, definidos pela BCP 14: **MUST** (obrigatório), **SHOULD** (recomendado, salvo bom motivo), **MAY** (opcional). Ler uma especificação com atenção a essas palavras evita confundir recomendação com obrigação.

## Registros da IANA

Valores numéricos que precisam ser únicos no mundo inteiro ficam em registros da IANA:

- **Números de protocolo IP:** 1 = ICMP, 6 = TCP, 17 = UDP, 58 = ICMPv6.
- **Portas:** 53 = DNS, 80 = HTTP, 443 = HTTPS. São **convenções**: um serviço pode usar outra porta, e a porta sozinha não prova qual protocolo está em uso.
- **Blocos especiais:** endereços privados, de documentação e de loopback.

## Exemplo cotidiano e técnico

Pedir um café segue um protocolo: você diz o pedido, o atendente confirma, você paga, ele entrega. Se o atendente não entende, pede para repetir — tratamento de erro.

No HTTP, o cliente envia uma linha de requisição (`GET /index.html HTTP/1.1`), cabeçalhos e uma linha em branco; o servidor responde com uma linha de status (`HTTP/1.1 200 OK`), cabeçalhos e o corpo. Uma mensagem fora desse formato recebe `400 Bad Request`.

## Relação com cibersegurança

Muitas vulnerabilidades nascem de implementações que aceitam mensagens fora do padrão ou interpretam campos ambíguos de forma diferente. Testes de conformidade e validação rigorosa de entradas reduzem esse risco. Protocolos antigos criados sem preocupação com segurança, como Telnet e FTP sem TLS, transmitem credenciais em texto claro.

## Aplicação no NetAtlas

Em **Análise de pacotes**, cada campo exibido corresponde a um campo definido numa especificação. Comparar o que a captura mostra com o diagrama de cabeçalho na [biblioteca de protocolos](#protocols) é uma ótima forma de estudar.

## Perguntas de revisão

Q: Quais três aspectos um protocolo define?
A: Sintaxe (formato), semântica (significado) e temporização/ordem das mensagens.

Q: Uma RFC pode ser corrigida depois de publicada?
A: Não diretamente; publica-se uma nova RFC que a atualiza ou a torna obsoleta.

Q: Se um serviço responde na porta 443, isso prova que é HTTPS?
A: Não. A porta é apenas uma convenção; é preciso observar o protocolo de fato, por exemplo iniciando um handshake TLS.
