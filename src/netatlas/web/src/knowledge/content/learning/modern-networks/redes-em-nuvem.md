---
title: Redes em nuvem — redes virtuais privadas, sub-redes, gateways e grupos de segurança
summary: Como provedores de nuvem oferecem redes isoladas por cliente, sub-redes públicas e privadas, gateways de Internet e de NAT, regras de segurança, conexão com redes locais e o modelo de responsabilidade compartilhada.
order: 3
level: Intermediário
keywords:
  [
    nuvem,
    cloud,
    rede virtual,
    vpc,
    vnet,
    sub-rede pública,
    sub-rede privada,
    internet gateway,
    nat gateway,
    grupo de segurança,
    security group,
    acl de rede,
    peering,
    vpn,
    conexão dedicada,
    região,
    zona de disponibilidade,
    availability zone,
    responsabilidade compartilhada,
  ]
protocols: [ipv4, ipv6, tcp, udp]
labs: [subnetting, nat, firewall]
tools: [ip-tools, routes]
refs: [kurose, rfc1918, nist-800-41]
---

## Redes virtuais privadas na nuvem

Provedores de nuvem permitem criar uma **rede virtual privada** isolada para cada cliente (cada provedor usa seu nome comercial). O cliente escolhe um bloco de endereços privados, divide em sub-redes e define rotas e regras de tráfego — tudo por configuração, sem acesso ao hardware.

Por baixo, o provedor usa redes sobrepostas e virtualização para isolar milhares de clientes na mesma infraestrutura física. Ver [Virtualização e SDN](#learning/modern-networks/virtualizacao-e-sdn).

## Regiões e zonas

| Termo                   | Significado                                                                       |
| ----------------------- | --------------------------------------------------------------------------------- |
| Região                  | Área geográfica com data centers do provedor                                      |
| Zona de disponibilidade | Data center (ou grupo) independente dentro da região, com energia e rede próprias |

Distribuir servidores por várias zonas é a forma básica de alta disponibilidade na nuvem.

## Sub-redes públicas e privadas

| Tipo    | Rota para a Internet                                                         | Uso                                  |
| ------- | ---------------------------------------------------------------------------- | ------------------------------------ |
| Pública | Rota padrão para um **gateway de Internet**; instâncias podem ter IP público | Balanceadores, servidores de borda   |
| Privada | Sem rota direta de entrada; saída, se necessária, por um **gateway de NAT**  | Aplicações internas, bancos de dados |

Exemplo de plano com o bloco 10.20.0.0/16:

| Sub-rede      | Zona | Tipo    | Conteúdo       |
| ------------- | ---- | ------- | -------------- |
| 10.20.1.0/24  | A    | Pública | Balanceador    |
| 10.20.2.0/24  | B    | Pública | Balanceador    |
| 10.20.11.0/24 | A    | Privada | Aplicação      |
| 10.20.12.0/24 | B    | Privada | Aplicação      |
| 10.20.21.0/24 | A    | Privada | Banco de dados |
| 10.20.22.0/24 | B    | Privada | Banco de dados |

O planejamento usa as mesmas técnicas de [subnetting e VLSM](#learning/network/subnetting-cidr-vlsm). Escolha blocos que não colidam com as redes locais que serão conectadas.

## Controles de tráfego

Provedores oferecem dois níveis de filtragem, com nomes que variam:

| Controle           | Aplica-se a                 | Estado                    | Característica comum                         |
| ------------------ | --------------------------- | ------------------------- | -------------------------------------------- |
| Grupo de segurança | Cada instância ou interface | Com estado                | Apenas regras de permissão; o resto é negado |
| ACL de rede        | Cada sub-rede               | Frequentemente sem estado | Regras ordenadas de permitir e negar         |

A boa prática é permitir apenas o necessário entre camadas: Internet → balanceador na 443; balanceador → aplicação na porta da aplicação; aplicação → banco de dados na porta do banco.

## Conectando à rede local

- **VPN site a site** pela Internet, cifrada.
- **Conexão dedicada** contratada do provedor, com banda e latência mais previsíveis.
- **Peering** entre redes virtuais do mesmo provedor.

## Responsabilidade compartilhada

O provedor responde pela segurança **da** nuvem (data centers, hardware, rede física, virtualização). O cliente responde pela segurança **na** nuvem: configuração das redes virtuais e regras de acesso, sistemas operacionais, aplicações, dados e identidades. Grande parte dos incidentes em nuvem decorre de configurações do cliente, como armazenamento ou portas abertos indevidamente.

## Relação com cibersegurança

- Revise regras que permitem acesso de qualquer origem (0.0.0.0/0) a portas de administração.
- Use sub-redes privadas para o que não precisa estar exposto.
- Registre fluxos de rede e acessos à configuração da nuvem.
- Trate credenciais de acesso à API do provedor como chaves de toda a infraestrutura.

## Aplicação no NetAtlas

**Sub-redes** ajuda a planejar o bloco e as sub-redes de uma rede virtual. Se o NetAtlas rodar numa instância de nuvem, **Rotas** mostrará primeiro os saltos da rede do provedor; e diagnósticos só devem visar destinos que você está autorizado a testar, incluindo os do próprio provedor.

## Perguntas de revisão

Q: O que diferencia uma sub-rede pública de uma privada na nuvem?
A: A pública tem rota padrão para um gateway de Internet; a privada não recebe conexões de entrada da Internet.

Q: Para que serve um gateway de NAT numa sub-rede privada?
A: Para permitir que instâncias privadas iniciem conexões de saída para a Internet sem ficarem acessíveis de fora.

Q: No modelo de responsabilidade compartilhada, de quem é a configuração das regras de firewall da rede virtual?
A: Do cliente.
