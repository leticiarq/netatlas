---
acronym: BGP
name: Border Gateway Protocol
category: network
kind: Protocolo de roteamento exterior por vetor de caminho
layer: Rede (3) em função; mensagens transportadas em TCP
purpose: Trocar alcançabilidade de prefixos entre sistemas autônomos, aplicando políticas de roteamento.
transport: TCP
ports: 179 (TCP), por convenção
related: [tcp, ipv4, ipv6, ospf, rip]
refs: [rfc4271, rfc4632]
labs: [routing]
tools: [routes]
articles:
  [
    network/protocolos-de-roteamento,
    network/roteamento,
    fundamentals/como-funciona-a-internet,
  ]
keywords:
  [
    bgp,
    sistema autônomo,
    as,
    asn,
    vetor de caminho,
    as_path,
    peering,
    trânsito,
    internet,
    roteamento exterior,
    rpki,
  ]
---

## Funcionamento

Roteadores de borda formam sessões BGP sobre TCP com vizinhos de outros sistemas autônomos (eBGP) ou do mesmo (iBGP). Cada anúncio leva um prefixo e atributos, como a lista de sistemas autônomos atravessados (AS_PATH) e o próximo salto. A escolha da melhor rota segue políticas — preferência local, comprimento do caminho, acordos comerciais — e não apenas a menor distância. Laços são evitados descartando anúncios que já contêm o próprio AS.

## Tipos de mensagens

| Mensagem     | Função                               |
| ------------ | ------------------------------------ |
| OPEN         | Abrir a sessão e negociar parâmetros |
| UPDATE       | Anunciar ou retirar prefixos         |
| KEEPALIVE    | Manter a sessão ativa                |
| NOTIFICATION | Informar erro e encerrar             |

## Exemplo de comunicação

```text
AS 64500 (192.0.2.1) -> AS 64501 (192.0.2.2):179   OPEN
AS 64501 -> AS 64500                               OPEN, KEEPALIVE
AS 64501 -> AS 64500   UPDATE  198.51.100.0/24  AS_PATH 64501  NEXT_HOP 192.0.2.2
```

Os números de AS 64500–64511 e os prefixos usados são reservados para documentação.

## Características de segurança

O BGP aceita, por padrão, o que os vizinhos anunciam. Anúncios indevidos — acidentais ou maliciosos — podem desviar o tráfego de uma parte da Internet. Controles: filtros de prefixos por vizinho, validação de origem com RPKI, autenticação da sessão TCP e limites de quantidade de prefixos.
