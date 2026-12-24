---
title: Redes em contêineres — Docker e Kubernetes
summary: Namespaces de rede, pares veth e bridges, modos de rede do Docker, publicação de portas com NAT e o modelo de rede do Kubernetes com pods, services e políticas.
order: 2
level: Avançado
keywords:
  [
    contêiner,
    container,
    docker,
    kubernetes,
    k8s,
    namespace de rede,
    network namespace,
    veth,
    bridge,
    docker0,
    publicação de porta,
    port publishing,
    -p,
    host network,
    overlay,
    pod,
    service,
    clusterip,
    nodeport,
    ingress,
    network policy,
    dns interno,
    cni,
  ]
protocols: [ipv4, tcp, udp, dns]
labs: [nat, vlan]
tools: [dashboard, services]
refs: [docker-network, k8s-networking, rfc3022, kurose]
---

## Isolamento com namespaces

Um contêiner é um processo isolado pelo núcleo do sistema operacional. Para a rede, o isolamento vem do **namespace de rede**: cada contêiner tem suas próprias interfaces, endereços, tabela de rotas e regras de firewall, separadas das do host.

Para ligar esse espaço isolado ao mundo, usa-se um **par veth**: duas interfaces virtuais ligadas como as pontas de um cabo. Uma fica dentro do contêiner; a outra, no host, conectada a uma **bridge** (um switch virtual).

## Modos de rede do Docker

| Modo                         | Funcionamento                                                                                | Uso                                    |
| ---------------------------- | -------------------------------------------------------------------------------------------- | -------------------------------------- |
| bridge (padrão)              | Contêineres numa rede privada interna, ligados a uma bridge no host; saída para fora por NAT | Uso geral                              |
| bridge definida pelo usuário | Igual, mas com resolução de nomes entre contêineres da mesma rede                            | Aplicações com vários serviços         |
| host                         | O contêiner usa diretamente a pilha de rede do host                                          | Desempenho; perde o isolamento de rede |
| none                         | Sem rede                                                                                     | Tarefas isoladas                       |
| overlay                      | Rede que se estende por vários hosts, com encapsulamento                                     | Clusters                               |

## Publicação de portas

Um serviço dentro de um contêiner em rede bridge não é acessível de fora por padrão. Ao publicar uma porta (por exemplo, porta 8080 do host para a 80 do contêiner), o Docker cria regras de **NAT de destino** no host: conexões que chegam à porta 8080 são redirecionadas ao endereço interno do contêiner na porta 80. É o mesmo mecanismo de encaminhamento de portas visto em [NAT e PAT](#learning/network/nat-pat).

Cuidado: publicar uma porta sem especificar o endereço a expõe em **todas** as interfaces do host, inclusive as externas. Para acesso só local, associe a publicação a 127.0.0.1. Regras criadas pelo Docker também podem contornar firewalls do host configurados de forma ingênua.

## O modelo de rede do Kubernetes

O Kubernetes define requisitos que as implementações de rede (plugins CNI) devem cumprir:

- Cada **pod** (grupo de contêineres que compartilham a rede) tem seu próprio endereço IP.
- Pods se comunicam com quaisquer outros pods do cluster **sem NAT**.
- Contêineres de um mesmo pod se falam por `localhost`.

Como pods são criados e destruídos o tempo todo, seus IPs mudam. Por isso existem os **services**:

| Tipo de service | Função                                                                                   |
| --------------- | ---------------------------------------------------------------------------------------- |
| ClusterIP       | Um IP virtual estável dentro do cluster, que distribui conexões entre os pods do serviço |
| NodePort        | Expõe o serviço numa porta de cada nó                                                    |
| LoadBalancer    | Pede um balanceador externo ao provedor de nuvem                                         |

Um **DNS interno** dá nomes aos services, e um recurso de **Ingress** (ou equivalente) roteia requisições HTTP externas por nome e caminho.

## Políticas de rede

Por padrão, todos os pods podem falar com todos. **Network policies** permitem restringir: "o pod do banco de dados só aceita conexões dos pods da aplicação, na porta 5432". São a microssegmentação do mundo dos contêineres — quando o plugin de rede as implementa.

## Relação com cibersegurança

- Portas publicadas sem necessidade expõem serviços internos.
- O modo host elimina o isolamento de rede do contêiner.
- Sem políticas de rede, um pod comprometido alcança todo o cluster.
- Imagens e configurações devem evitar credenciais embutidas.

## Aplicação no NetAtlas

O NetAtlas pode rodar num contêiner. Nesse caso, o **Painel** mostra as interfaces do namespace do contêiner (geralmente uma interface virtual), não as do host, e o inventário passivo de **Dispositivos** só verá vizinhos dessa rede virtual. Os diagnósticos partem do contêiner e atravessam o NAT do host.

## Perguntas de revisão

Q: O que liga um contêiner à bridge do host?
A: Um par veth: uma ponta dentro do contêiner, outra conectada à bridge.

Q: Como uma porta publicada chega ao contêiner?
A: Por NAT de destino no host, que redireciona a porta do host para o endereço e porta internos do contêiner.

Q: Por que o Kubernetes usa services em vez de expor IPs de pods?
A: Porque pods são efêmeros e mudam de IP; o service oferece um endereço e um nome estáveis que distribuem as conexões.
