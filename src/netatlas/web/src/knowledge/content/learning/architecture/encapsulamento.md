---
title: Encapsulamento e desencapsulamento
summary: Como cada camada acrescenta seu cabeçalho aos dados recebidos de cima, quanto isso custa em bytes e como o receptor desfaz o processo.
order: 3
level: Iniciante
keywords:
  [
    encapsulamento,
    encapsulation,
    desencapsulamento,
    decapsulation,
    cabeçalho,
    header,
    payload,
    carga útil,
    trailer,
    overhead,
    pdu,
  ]
protocols: [ethernet, ipv4, tcp, udp, http]
labs: [encapsulation, real-pcap]
tools: [packets]
refs: [kurose, bonaventure, rfc791, rfc9293, rfc768, rfc894]
---

## Definição

**Encapsulamento** é o processo pelo qual cada camada, ao enviar, recebe os dados da camada de cima, trata-os como uma **carga útil** (payload) opaca e acrescenta um **cabeçalho** próprio — às vezes também um **trailer** no final. O resultado é a unidade de dados daquela camada.

**Desencapsulamento** é o inverso, no receptor: cada camada lê e remove o seu cabeçalho, usa as informações para decidir o que fazer e entrega o restante à camada de cima.

## Que problema resolve

Cada camada precisa de informações próprias para cumprir sua função — portas para o transporte, endereços IP para a rede, endereços MAC para o enlace — sem entender o conteúdo das demais. O encapsulamento permite isso: a camada de rede não precisa saber se carrega HTTP ou DNS; ela só olha o cabeçalho IP.

## Passo a passo

::: diagram encapsulation

1. **Aplicação:** produz a mensagem, por exemplo `GET / HTTP/1.1` com cabeçalhos.
2. **Transporte:** acrescenta o cabeçalho TCP (20 bytes sem opções) com portas de origem e destino, números de sequência e confirmação. Resultado: **segmento**. Com UDP, o cabeçalho tem 8 bytes e o resultado é um **datagrama UDP**.
3. **Rede:** acrescenta o cabeçalho IPv4 (20 bytes sem opções) com endereços IP, TTL e o número do protocolo transportado (6 para TCP, 17 para UDP). Resultado: **pacote** ou **datagrama IP**.
4. **Enlace:** acrescenta o cabeçalho Ethernet (14 bytes: MAC de destino, MAC de origem, EtherType 0x0800 para IPv4) e o trailer FCS (4 bytes). Resultado: **quadro**.
5. **Física:** transmite os bits do quadro, precedidos de preâmbulo e delimitador.

No receptor, a ordem se inverte: a placa verifica o FCS e o MAC de destino; o IP verifica o endereço e consulta o campo Protocolo; o TCP usa a porta de destino para achar o socket; a aplicação recebe a mensagem.

## Como cada camada sabe para quem entregar

Cada cabeçalho contém um campo que identifica a camada de cima — é isso que permite o desencapsulamento:

| Cabeçalho | Campo            | Exemplos de valor                          |
| --------- | ---------------- | ------------------------------------------ |
| Ethernet  | EtherType        | 0x0800 = IPv4, 0x86DD = IPv6, 0x0806 = ARP |
| IPv4      | Protocolo        | 1 = ICMP, 6 = TCP, 17 = UDP                |
| IPv6      | Next Header      | 6 = TCP, 17 = UDP, 58 = ICMPv6             |
| TCP/UDP   | Porta de destino | identifica o socket/processo               |

## Custo do encapsulamento

Os cabeçalhos são **overhead**: bytes que não são dados da aplicação. Para uma mensagem de M bytes sobre TCP, IPv4 e Ethernet, sem opções:

```text
quadro = M + 20 (TCP) + 20 (IPv4) + 14 (Ethernet) + 4 (FCS) bytes
eficiência = M / quadro
```

Com M = 1460 bytes (o máximo que cabe num quadro Ethernet de 1500 bytes de payload), a eficiência é 1460 / 1518 ≈ 96%. Com M = 10 bytes, o quadro tem 68 bytes e a eficiência cai para cerca de 15%. Com M = 1 byte, o datagrama IP tem só 41 bytes, abaixo do mínimo de 46 bytes de payload do Ethernet; a placa completa com preenchimento, o quadro fica com 64 bytes e a eficiência cai para cerca de 1,6%. Mensagens pequenas desperdiçam muita capacidade.

::: lab encapsulation

## Cabeçalhos e campos

Cada cabeçalho tem campos de tamanho e significado definidos pela especificação. Explore os campos do segmento TCP:

::: diagram header tcp

## Tunelamento: encapsular dentro de encapsular

Nada impede que uma camada encapsule outra unidade completa. Uma VPN encapsula pacotes IP inteiros dentro de outro pacote IP (cifrado); VXLAN encapsula quadros Ethernet inteiros em UDP. O princípio é o mesmo, só que a "camada de cima" é outra camada de rede ou enlace. Ver [VPN](#learning/security/vpn).

## Relação com cibersegurança

- Cifrar numa camada protege tudo o que está acima dela: o TLS protege o HTTP, mas não esconde os cabeçalhos IP e TCP.
- Firewalls inspecionam cabeçalhos; um tráfego dentro de um túnel cifrado só pode ser filtrado pelos cabeçalhos externos.
- Analisadores de pacotes fazem exatamente o desencapsulamento, camada por camada, para exibir cada campo.

## Aplicação no NetAtlas

A **Análise de pacotes** do NetAtlas resume os protocolos de cada pacote de uma captura PCAP autorizada — o resultado de desencapsular quadro, pacote e segmento.

## Erros comuns

- **"O roteador abre o pacote até a aplicação."** O roteador comum lê até o cabeçalho IP.
- **"O endereço MAC viaja de ponta a ponta."** O cabeçalho Ethernet é reescrito a cada salto; o cabeçalho IP permanece (exceto TTL, checksum e, com NAT, endereços e portas).

## Perguntas de revisão

Q: Que campo do cabeçalho IPv4 indica se a carga útil é TCP ou UDP?
A: O campo Protocolo (6 para TCP, 17 para UDP).

Q: Quantos bytes de cabeçalho e trailer são acrescentados a uma mensagem enviada por TCP, IPv4 e Ethernet, sem opções?
A: 20 + 20 + 14 + 4 = 58 bytes.

Q: O que muda no quadro quando um roteador encaminha um pacote para o próximo enlace?
A: Um novo cabeçalho de enlace é criado, com novos MACs de origem e destino; no IP mudam TTL e checksum.
