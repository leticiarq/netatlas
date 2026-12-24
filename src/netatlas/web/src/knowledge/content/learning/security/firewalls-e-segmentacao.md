---
title: Firewalls, ACLs, segmentação e DMZ
summary: Como firewalls aplicam políticas de tráfego — filtragem sem e com estado, ACLs ordenadas, política padrão, firewalls de aplicação — e como segmentação e DMZ limitam o alcance de incidentes.
order: 5
level: Intermediário
keywords:
  [
    firewall,
    acl,
    lista de controle de acesso,
    access control list,
    regra,
    rule,
    política padrão,
    default deny,
    stateless,
    stateful,
    com estado,
    sem estado,
    waf,
    ngfw,
    segmentação,
    segmentation,
    dmz,
    zona desmilitarizada,
    microssegmentação,
    zero trust,
  ]
protocols: [tcp, udp, icmp, ipv4, ipv6]
labs: [firewall, vlan]
tools: [security, settings]
refs: [nist-800-41, cartilha-certbr, kurose]
---

## Definição

Um **firewall** aplica uma **política de segurança** ao tráfego que passa por ele: cada pacote ou conexão é comparado a regras e **permitido** ou **negado**. Pode ser um equipamento dedicado, uma função do roteador, um serviço de nuvem ou software no próprio host.

## Listas de controle de acesso (ACL)

Uma ACL é uma lista **ordenada** de regras. Cada regra combina critérios e uma ação:

| Nº  | Ação                       | Protocolo | Origem          | Destino    | Porta |
| --- | -------------------------- | --------- | --------------- | ---------- | ----- |
| 1   | Permitir                   | TCP       | qualquer        | 192.0.2.10 | 443   |
| 2   | Permitir                   | TCP       | 198.51.100.0/24 | 192.0.2.10 | 22    |
| 3   | Negar                      | TCP       | qualquer        | 192.0.2.10 | 22    |
| 4   | Permitir                   | ICMP      | qualquer        | 192.0.2.10 | —     |
| —   | **Política padrão: negar** |           |                 |            |       |

Regras importantes:

- **A primeira regra que corresponde decide**; as seguintes não são avaliadas.
- A **ordem importa**: se a regra 3 viesse antes da 2, ninguém acessaria o SSH.
- Se nada corresponder, vale a **política padrão**. A prática recomendada é **negar por padrão** e permitir só o necessário.
- Regras de porta só se aplicam a protocolos que têm portas (TCP, UDP); ICMP é identificado por tipo e código.

::: lab firewall

## Sem estado e com estado

| Tipo                   | Como decide                                                                 | Limitação                                                         |
| ---------------------- | --------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| Sem estado (stateless) | Cada pacote isoladamente                                                    | Para permitir respostas, é preciso abrir portas de retorno amplas |
| Com estado (stateful)  | Acompanha conexões; respostas de conexões permitidas passam automaticamente | Consome memória por conexão; tabela pode ser alvo de esgotamento  |

Num firewall com estado, uma regra "permitir saída TCP para 443" basta: as respostas do servidor são reconhecidas como parte da conexão.

## Além das portas

- **Firewalls de aplicação (WAF):** entendem HTTP e bloqueiam padrões de ataque como injeções.
- **Firewalls de nova geração:** identificam aplicações e usuários, não apenas portas.
- **Firewall no host:** controla o tráfego de cada máquina; complementa o de rede.

Lembre que portas são convenções: bloquear a porta de um serviço não impede que ele rode em outra.

## Segmentação

**Segmentar** é dividir a rede em zonas com níveis de confiança diferentes e controlar o tráfego entre elas. Exemplos de zonas: usuários, servidores internos, convidados, IoT, gerência.

Benefícios:

- Um dispositivo comprometido alcança menos coisas (contenção de **movimento lateral**).
- Políticas ficam mais claras: "convidados só acessam a Internet".
- O monitoramento das fronteiras entre zonas revela comportamentos anormais.

Ferramentas: sub-redes, VLANs, firewalls entre zonas e, em ambientes virtualizados, **microssegmentação** (regras por carga de trabalho).

## DMZ

A **DMZ** (zona desmilitarizada) é uma zona para serviços expostos à Internet — servidor web, servidor de e-mail. A política típica:

| Origem → Destino   | Política                             |
| ------------------ | ------------------------------------ |
| Internet → DMZ     | Só as portas dos serviços publicados |
| DMZ → Rede interna | Negado, salvo exceções específicas   |
| Rede interna → DMZ | Permitido conforme necessidade       |
| DMZ → Internet     | Restrito ao necessário               |

Se um servidor da DMZ for comprometido, o atacante ainda não está na rede interna.

## Confiança zero

O modelo de **confiança zero** (zero trust) parte do princípio de que estar "dentro da rede" não garante confiança: cada acesso é autenticado e autorizado individualmente, com base na identidade, no dispositivo e no contexto. Segmentação e firewalls continuam relevantes, mas não são a única barreira.

## Erros comuns

- Regras permissivas "temporárias" que nunca são removidas.
- Regras antigas que ninguém sabe para que servem.
- Bloquear todo ICMP (quebra a descoberta de MTU).
- Política só para IPv4, com IPv6 liberado.

## Aplicação no NetAtlas

O laboratório de firewall é uma **simulação**: avalia pacotes contra uma lista de regras na ordem, sem alterar nenhum firewall real. Em **Configurações**, o NetAtlas mostra o escopo autorizado pelo operador do servidor — uma espécie de "política" que limita quais destinos e portas os diagnósticos podem alcançar.

## Perguntas de revisão

Q: Numa ACL, o que acontece quando duas regras correspondem ao mesmo pacote?
A: Vale a primeira na ordem; as seguintes não são avaliadas.

Q: Por que um firewall com estado simplifica as regras?
A: Porque reconhece as respostas de conexões já permitidas, sem exigir regras de retorno.

Q: Para que serve uma DMZ?
A: Para isolar serviços expostos à Internet da rede interna, limitando o impacto se forem comprometidos.
