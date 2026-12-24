---
title: Protocolos de roteamento — RIP, OSPF e BGP
summary: Roteamento interior e exterior, sistemas autônomos, como RIP, OSPF e BGP funcionam, que transporte usam e o papel das políticas no roteamento da Internet.
order: 11
level: Avançado
keywords:
  [
    rip,
    ospf,
    bgp,
    igp,
    egp,
    sistema autônomo,
    autonomous system,
    as,
    área,
    backbone,
    lsa,
    as-path,
    política,
    peering,
    trânsito,
    sequestro de rota,
    route hijack,
    rpki,
  ]
protocols: [rip, ospf, bgp, udp, tcp, ipv4]
labs: [routing]
tools: [routes]
refs: [rfc2453, rfc2080, rfc2328, rfc5340, rfc4271, kurose, bonaventure]
---

## Interior e exterior

A Internet é formada por **sistemas autônomos** (AS): redes sob uma administração única, identificadas por um número (ASN). O roteamento acontece em dois níveis:

| Nível          | Pergunta                                | Protocolos       | Critério principal            |
| -------------- | --------------------------------------- | ---------------- | ----------------------------- |
| Interior (IGP) | Qual o melhor caminho dentro do meu AS? | RIP, OSPF, IS-IS | Desempenho (custo, distância) |
| Exterior (EGP) | Por quais ASes alcanço cada prefixo?    | BGP              | Política e acordos comerciais |

Essa divisão permite escala (cada AS esconde seus detalhes internos) e autonomia (cada administração escolhe seu IGP e sua política).

## RIP

O **RIP** (Routing Information Protocol, versão 2 na RFC 2453; RIPng para IPv6) é um protocolo de **vetor de distância**:

- Métrica: número de saltos. Máximo 15; 16 significa inalcançável.
- Envia a tabela inteira aos vizinhos a cada 30 segundos.
- Transporte: **UDP, porta 520** (RIPng usa a porta 521).
- Convergência lenta; adequado apenas a redes pequenas e laboratórios.

## OSPF

O **OSPF** (Open Shortest Path First; versão 2 para IPv4 na RFC 2328, versão 3 para IPv6 na RFC 5340) é um protocolo de **estado de enlace**:

- Cada roteador descobre vizinhos com mensagens Hello e forma adjacências.
- Anúncios de estado de enlace (LSAs) são inundados na área; todos montam a mesma base de dados de topologia.
- Cada roteador calcula os menores caminhos com Dijkstra.
- Métrica: custo configurável, frequentemente derivado da largura de banda.
- **Áreas** organizam redes grandes: a área 0 é o backbone, e as demais se ligam a ela, reduzindo o volume de inundação.
- Transporte: o OSPF roda **diretamente sobre IP**, com número de protocolo 89. **Não usa TCP nem UDP, e portanto não usa portas.** Usa endereços multicast como 224.0.0.5 (todos os roteadores OSPF).

## BGP

O **BGP** (Border Gateway Protocol, versão 4 na RFC 4271) interliga os sistemas autônomos e é o protocolo que mantém a Internet unida.

- Tipo: **vetor de caminho** — cada anúncio traz a lista de ASes atravessados (AS-PATH), o que permite detectar laços.
- Sessões entre vizinhos (peers) configurados manualmente, sobre **TCP, porta 179**.
- **eBGP** entre ASes diferentes; **iBGP** para distribuir as rotas externas dentro do AS.
- A escolha de rotas segue uma sequência de atributos — preferência local, tamanho do AS-PATH, origem e outros —, mas o que domina é a **política**: um AS pode preferir um caminho mais longo por ser mais barato, e pode recusar-se a transportar tráfego entre dois provedores que não são seus clientes.

### Exemplo de anúncio

O AS 64500 anuncia o prefixo 203.0.113.0/24. O AS 64501, vizinho, propaga com AS-PATH "64501 64500". Um terceiro AS que recebe esse anúncio sabe que, para alcançar 203.0.113.0/24, o tráfego passará por 64501 e depois 64500. (Os números 64496 a 64511 são reservados para documentação.)

## Comparação

|            | RIP                | OSPF                          | BGP                  |
| ---------- | ------------------ | ----------------------------- | -------------------- |
| Tipo       | Vetor de distância | Estado de enlace              | Vetor de caminho     |
| Escopo     | Interior           | Interior                      | Exterior (e iBGP)    |
| Métrica    | Saltos             | Custo                         | Atributos e política |
| Transporte | UDP 520            | IP, protocolo 89 (sem portas) | TCP 179              |
| Escala     | Pequena            | Grande, com áreas             | A Internet inteira   |

::: lab routing

## Relação com cibersegurança

- **Sequestro de rota (route hijack):** um AS anuncia prefixos que não lhe pertencem, por erro ou má-fé, e atrai o tráfego. Mitigações: filtros de prefixo nos provedores e validação de origem com **RPKI**.
- **Vazamento de rota:** um AS repassa rotas que deveria manter para si, criando desvios.
- Sessões de roteamento devem usar autenticação e aceitar apenas vizinhos esperados; interfaces de usuários não devem participar do OSPF.

## Aplicação no NetAtlas

O NetAtlas não consulta protocolos de roteamento. **Rotas** mostra o efeito deles: o caminho que os pacotes realmente seguem até um destino autorizado.

## Perguntas de revisão

Q: O OSPF usa TCP ou UDP?
A: Nenhum dos dois. Roda diretamente sobre IP, com número de protocolo 89, e não usa portas.

Q: Por que o BGP não escolhe sempre o caminho com menos saltos?
A: Porque as decisões entre ASes seguem políticas e acordos comerciais, que têm prioridade sobre o tamanho do caminho.

Q: Qual o valor de métrica que o RIP considera inalcançável?
A: 16 saltos.
