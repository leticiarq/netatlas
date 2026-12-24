---
acronym: ARP
name: Address Resolution Protocol
category: data-link
kind: Protocolo de resolução de endereços entre a camada de rede (IPv4) e a de enlace
layer: Entre enlace e rede (2/3)
purpose: Descobrir o endereço MAC correspondente a um endereço IPv4 no mesmo enlace.
transport: Encapsulado diretamente em quadros Ethernet (EtherType 0x0806), sem IP
ports: Não usa portas
header: arp
sequence: arp
related: [ethernet, ipv4, ndp, dhcp]
refs: [rfc826, rfc5227, rfc9542]
labs: [arp, real-discovery]
tools: [devices, packets]
articles:
  [data-link/arp-e-ndp, data-link/ethernet, fundamentals/formas-de-comunicacao]
keywords:
  [
    arp,
    resolução de endereço,
    mac,
    tabela arp,
    arp cache,
    request,
    reply,
    gratuito,
    spoofing,
  ]
---

## Funcionamento

Antes de enviar um datagrama IPv4 por Ethernet, o host precisa do MAC do próximo nó: o próprio destino, se estiver na mesma sub-rede, ou o gateway padrão, se não estiver. Ele consulta a tabela ARP; se não encontrar, envia um ARP Request em broadcast perguntando quem tem aquele IP. O dono responde em unicast com seu MAC, e o resultado fica em cache por um tempo limitado.

## Tipos de mensagens

| Operação     | Código                              | Envio     | Função                                  |
| ------------ | ----------------------------------- | --------- | --------------------------------------- |
| Request      | 1                                   | Broadcast | "Quem tem o IP X? Responda a Y"         |
| Reply        | 2                                   | Unicast   | "O IP X está no MAC M"                  |
| ARP gratuito | Request ou Reply sobre o próprio IP | Broadcast | Detectar conflito ou atualizar vizinhos |

## Exemplo de comunicação

```text
192.0.2.10 -> broadcast  : Who has 192.0.2.1? Tell 192.0.2.10
192.0.2.1  -> 192.0.2.10 : 192.0.2.1 is at 00:00:5e:00:53:01
```

## Características de segurança

O ARP não autentica respostas, e hosts aceitam associações de qualquer remetente. Isso permite o envenenamento de ARP e a interceptação de tráfego na rede local. Mitigações: inspeção dinâmica de ARP em switches gerenciáveis, segmentação, entradas estáticas para equipamentos críticos e criptografia fim a fim.
