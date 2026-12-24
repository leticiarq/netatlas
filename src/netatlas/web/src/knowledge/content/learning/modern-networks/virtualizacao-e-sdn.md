---
title: Virtualização de redes e SDN
summary: Switches virtuais, redes sobrepostas (overlay) como VXLAN, separação entre plano de controle e plano de dados, controladores SDN e virtualização de funções de rede.
order: 1
level: Avançado
keywords:
  [
    virtualização,
    virtualization,
    switch virtual,
    virtual switch,
    hipervisor,
    hypervisor,
    overlay,
    underlay,
    vxlan,
    sdn,
    software defined networking,
    redes definidas por software,
    controlador,
    controller,
    openflow,
    plano de controle,
    plano de dados,
    nfv,
    network function virtualization,
  ]
protocols: [ethernet, udp, ipv4]
labs: [vlan, routing]
tools: [routes]
refs: [rfc7426, rfc7348, kurose, ieee-8021q]
---

## Virtualização de redes

Em servidores com virtualização, várias máquinas virtuais compartilham o mesmo hardware. Elas precisam de rede, e o hipervisor oferece:

- **Interfaces virtuais** para cada máquina virtual;
- um **switch virtual**, em software, que liga essas interfaces entre si e à placa física;
- suporte a **VLANs**, marcando o tráfego de cada máquina virtual conforme sua rede.

Para as máquinas virtuais, tudo se parece com uma rede física comum. Para o operador, a rede passa a ser criada e alterada por configuração, sem mexer em cabos.

## Redes sobrepostas (overlay)

Em data centers grandes, as 4094 VLANs do 802.1Q não bastam, e máquinas virtuais precisam se mover entre servidores em locais diferentes da rede física mantendo seus endereços. A solução são as **redes sobrepostas**:

- A **underlay** é a rede física IP, que só precisa levar pacotes entre servidores.
- A **overlay** são redes lógicas criadas por cima, encapsulando o tráfego das máquinas virtuais.

O **VXLAN** (RFC 7348) encapsula quadros Ethernet inteiros dentro de UDP/IP, com um identificador de rede de 24 bits — cerca de 16 milhões de redes lógicas.

```text
| IP externo (servidor A → servidor B) | UDP | VXLAN (VNI) | [ quadro Ethernet da VM ] |
```

É encapsulamento de novo: uma "camada de enlace" carregada dentro da camada de transporte de outra rede.

## SDN — redes definidas por software

Num roteador tradicional, os planos de controle e de dados estão no mesmo equipamento, e cada roteador calcula suas próprias tabelas trocando mensagens com os vizinhos. Na abordagem **SDN** (RFC 7426):

| Elemento                                                 | Função                                                                                                              |
| -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Plano de dados                                           | Switches e roteadores simples que encaminham conforme tabelas recebidas                                             |
| Controlador (plano de controle centralizado logicamente) | Tem visão global da rede e calcula as tabelas                                                                       |
| Aplicações de controle                                   | Implementam políticas: roteamento, balanceamento, segurança                                                         |
| Interfaces                                               | Para o controlador programar os equipamentos (por exemplo, OpenFlow) e para as aplicações falarem com o controlador |

Os equipamentos passam a ser programáveis: uma regra pode combinar campos de várias camadas (MAC, IP, portas) e definir ações (encaminhar, descartar, reescrever, enviar ao controlador). Kurose e Ross chamam isso de **encaminhamento generalizado** (correspondência e ação).

### Vantagens e cuidados

- Mudanças de política aplicadas a toda a rede de uma vez, de forma automatizável.
- Visão global facilita engenharia de tráfego e segmentação fina.
- O controlador vira componente crítico: precisa de redundância e de proteção rigorosa, pois quem o controla controla a rede.

## NFV — virtualização de funções de rede

Funções que antes exigiam equipamentos dedicados — firewall, balanceador, roteador de borda, partes do núcleo de redes móveis — passam a rodar como software em servidores comuns. Isso acelera a implantação e permite escalar sob demanda, ao custo de desempenho e complexidade operacional.

## Relação com cibersegurança

- Redes virtuais permitem **microssegmentação**: regras de firewall por máquina virtual ou contêiner.
- Tráfego entre máquinas virtuais no mesmo servidor nem passa pela rede física — ferramentas de monitoramento precisam enxergar o switch virtual.
- Configurações erradas se propagam rapidamente quando tudo é automatizado; revisão e testes das mudanças são essenciais.

## Aplicação no NetAtlas

Se o servidor do NetAtlas rodar numa máquina virtual, suas interfaces serão virtuais (o **Painel** indica o tipo de cada interface), e **Rotas** pode mostrar saltos do ambiente de virtualização antes da rede física.

## Perguntas de revisão

Q: Qual a diferença entre underlay e overlay?
A: A underlay é a rede física IP; a overlay são redes lógicas criadas por encapsulamento sobre ela.

Q: O que o VXLAN encapsula e em qual protocolo?
A: Quadros Ethernet inteiros, dentro de UDP sobre IP.

Q: O que muda no plano de controle com SDN?
A: Ele passa a ser logicamente centralizado num controlador que programa os equipamentos de encaminhamento.
