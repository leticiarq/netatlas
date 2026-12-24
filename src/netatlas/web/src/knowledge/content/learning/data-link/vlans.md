---
title: VLANs e IEEE 802.1Q
summary: Como dividir um switch em várias redes lógicas, portas access e trunk, a tag 802.1Q, roteamento entre VLANs e o uso de VLANs para segmentação.
order: 6
level: Intermediário
keywords:
  [
    vlan,
    virtual lan,
    802.1q,
    dot1q,
    tag,
    etiqueta,
    vid,
    porta access,
    access port,
    porta trunk,
    trunk,
    vlan nativa,
    native vlan,
    roteamento entre vlans,
    inter-vlan routing,
    segmentação,
    router on a stick,
  ]
protocols: [ethernet, ipv4]
labs: [vlan]
tools: [ip-tools]
refs: [ieee-8021q, kurose, netacad-essentials, nist-800-41]
---

## Definição

Uma **VLAN** (Virtual LAN) é um domínio de broadcast lógico criado dentro de um ou mais switches. Hosts na mesma VLAN se comunicam como se estivessem no mesmo switch; hosts em VLANs diferentes ficam isolados na camada de enlace, mesmo ligados ao mesmo equipamento.

## Que problema resolve

Sem VLANs, separar setores exigiria switches físicos separados para cada um. Com VLANs:

- um switch atende vários grupos (financeiro, visitantes, câmeras, telefones IP);
- mudar alguém de grupo é reconfigurar uma porta, não trocar cabos;
- domínios de broadcast ficam menores;
- o tráfego entre grupos passa obrigatoriamente por um roteador ou firewall, onde se aplica política.

## Portas access e trunk

| Tipo de porta | Quantas VLANs | Quadros                                   | Uso                                                                           |
| ------------- | ------------- | ----------------------------------------- | ----------------------------------------------------------------------------- |
| Access        | Uma           | Sem tag; o switch associa a VLAN da porta | Computadores, impressoras, câmeras                                            |
| Trunk         | Várias        | Com tag 802.1Q indicando a VLAN           | Ligação entre switches, switch e roteador, switch e servidor de virtualização |

O host ligado a uma porta access não sabe que existe VLAN: envia quadros comuns.

## A tag 802.1Q

Em portas trunk, o switch insere 4 bytes no quadro Ethernet, entre o MAC de origem e o EtherType:

| Campo | Bits | Função                                                    |
| ----- | ---- | --------------------------------------------------------- |
| TPID  | 16   | Valor 0x8100: indica que há uma tag                       |
| PCP   | 3    | Prioridade (0 a 7), usada em QoS                          |
| DEI   | 1    | Indica quadro elegível para descarte sob congestionamento |
| VID   | 12   | Identificador da VLAN: 1 a 4094 utilizáveis               |

Com a tag, o quadro máximo passa de 1518 para 1522 bytes. Veja a posição da tag no diagrama do quadro em [Ethernet](#learning/data-link/ethernet).

### VLAN nativa

Num trunk, quadros de uma VLAN — a **nativa** — podem trafegar sem tag. Isso é fonte de erros de configuração e de um ataque conhecido (salto de VLAN por dupla etiqueta). Boa prática: usar como nativa uma VLAN sem hosts ou etiquetar todas.

## Roteamento entre VLANs

Cada VLAN costuma corresponder a uma sub-rede IP. Para que se comuniquem, é preciso roteamento:

1. **Roteador com subinterfaces (router on a stick):** um trunk até o roteador, com uma subinterface e um gateway por VLAN.
2. **Switch de camada 3:** interfaces virtuais por VLAN, roteando em hardware.
3. **Firewall:** quando se quer política entre as VLANs, o gateway de cada uma fica no firewall.

## Exemplo

| VLAN | Nome           | Sub-rede       | Gateway     |
| ---- | -------------- | -------------- | ----------- |
| 10   | Administrativo | 192.0.2.0/26   | 192.0.2.1   |
| 20   | Visitantes     | 192.0.2.64/26  | 192.0.2.65  |
| 30   | Câmeras        | 192.0.2.128/26 | 192.0.2.129 |

Um visitante na VLAN 20 envia um broadcast: só hosts da VLAN 20 recebem. Para acessar a VLAN 10, o tráfego precisa passar pelo gateway, onde o firewall pode negar.

::: lab vlan

## Relação com cibersegurança

VLANs são uma ferramenta central de **segmentação**, mas isolamento de enlace não é política de segurança completa: o que define quem fala com quem é a regra aplicada no roteamento entre VLANs. Cuidados: desativar negociação automática de trunk em portas de usuário, não usar a VLAN 1 para hosts, tratar a VLAN de gerência como sensível.

## Aplicação no NetAtlas

**Sub-redes** ajuda a planejar a sub-rede de cada VLAN com VLSM. O NetAtlas não configura switches.

## Perguntas de revisão

Q: Qual a diferença entre porta access e trunk?
A: A access pertence a uma VLAN e envia quadros sem tag; a trunk carrega várias VLANs, identificadas pela tag 802.1Q.

Q: Quantos bits tem o identificador de VLAN e quantas VLANs utilizáveis ele permite?
A: 12 bits; 4094 VLANs utilizáveis (0 e 4095 são reservados).

Q: Dois hosts em VLANs diferentes do mesmo switch se comunicam diretamente?
A: Não. O tráfego precisa passar por um roteador ou switch de camada 3.
