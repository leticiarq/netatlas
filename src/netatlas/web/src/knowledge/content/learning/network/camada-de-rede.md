---
title: A camada de rede — encaminhamento, roteamento e planos de dados e de controle
summary: O que a camada de rede faz, a diferença entre encaminhar e rotear, planos de dados e de controle, o serviço de melhor esforço e o gateway padrão.
order: 1
level: Iniciante
keywords:
  [
    camada de rede,
    network layer,
    encaminhamento,
    forwarding,
    roteamento,
    routing,
    plano de dados,
    data plane,
    plano de controle,
    control plane,
    melhor esforço,
    best effort,
    gateway padrão,
    default gateway,
    sdn,
  ]
protocols: [ipv4, ipv6, icmp, ospf, bgp]
labs: [routing, ttl, real-traceroute]
tools: [routes, diagnostics]
refs: [kurose, rfc791, rfc8200, rfc1122, rfc7426, bonaventure]
---

## Definição

A **camada de rede** leva datagramas de um host de origem a um host de destino, atravessando várias redes interligadas por roteadores. Diferentemente do transporte, ela está presente **em todos os hosts e roteadores** do caminho.

O protocolo central é o **IP**, em duas versões em uso: IPv4 e IPv6. Junto com ele trabalham o ICMP (mensagens de erro e diagnóstico) e os protocolos de roteamento.

## Duas funções: encaminhar e rotear

| Função                          | Pergunta                                               | Escala de tempo              | Onde                           |
| ------------------------------- | ------------------------------------------------------ | ---------------------------- | ------------------------------ |
| **Encaminhamento** (forwarding) | Por qual interface sai este pacote?                    | Nanossegundos, por pacote    | Plano de dados, em hardware    |
| **Roteamento** (routing)        | Qual caminho os pacotes devem seguir até cada destino? | Segundos, quando a rede muda | Plano de controle, em software |

Analogia: numa viagem, o roteamento é planejar a rota no mapa; o encaminhamento é, em cada cruzamento, olhar a placa e virar para o lado certo.

## Plano de dados e plano de controle

- **Plano de dados:** a função local de cada roteador de olhar o cabeçalho de um pacote que chega e decidir a saída consultando a **tabela de encaminhamento**.
- **Plano de controle:** a lógica que **preenche** essas tabelas. Pode ser distribuída — cada roteador roda algoritmos de roteamento e troca informações com os vizinhos (OSPF, BGP) — ou centralizada num controlador remoto, como nas redes definidas por software. Ver [Virtualização e SDN](#learning/modern-networks/virtualizacao-e-sdn).

## Serviço de melhor esforço

O IP não garante:

- que o datagrama chegue;
- que chegue em ordem;
- que chegue dentro de um prazo;
- que haja largura de banda mínima.

Essa simplicidade é deliberada: o núcleo da rede fica simples e rápido, e garantias, quando necessárias, são implementadas nos sistemas finais (TCP, QUIC, aplicações).

## Como um host decide para onde enviar

Todo host tem sua própria tabela de rotas, normalmente pequena:

| Destino                 | Próximo salto  | Interface |
| ----------------------- | -------------- | --------- |
| 192.0.2.0/24            | entrega direta | eth0      |
| 0.0.0.0/0 (rota padrão) | 192.0.2.1      | eth0      |

1. Se o destino pertence à própria sub-rede, o host o entrega diretamente (descobrindo o MAC via ARP ou NDP).
2. Caso contrário, envia ao **gateway padrão** — o roteador indicado pela rota padrão.

Um gateway mal configurado produz um sintoma clássico: o host fala com os vizinhos da sub-rede, mas não alcança nada fora dela.

## Dentro de um roteador

1. **Portas de entrada:** recebem o quadro, retiram o cabeçalho de enlace e consultam a tabela de encaminhamento.
2. **Elemento de comutação:** transfere o pacote para a porta de saída.
3. **Portas de saída:** enfileiram o pacote e o transmitem com um novo cabeçalho de enlace.
4. **Processador de roteamento:** executa o plano de controle e atualiza a tabela.

Filas se formam nas portas de saída quando chegam mais pacotes do que o enlace consegue transmitir; quando transbordam, pacotes são descartados.

## Relação com cibersegurança

- O IP não autentica o endereço de origem: pacotes podem ser forjados (**IP spoofing**). Provedores aplicam filtragem na borda para reduzir isso.
- O plano de controle é alvo valioso: rotas falsas desviam tráfego.
- Proteger o acesso de gerência dos roteadores é tão importante quanto filtrar o tráfego que passa por eles.

## Aplicação no NetAtlas

**Rotas** executa um traceroute limitado até um destino autorizado e mostra os roteadores que responderam. **Conectividade** verifica se o destino é alcançável.

::: experiment traceroute

## Perguntas de revisão

Q: Qual a diferença entre encaminhamento e roteamento?
A: Encaminhamento é a decisão local, por pacote, de qual interface usar; roteamento é o processo que calcula os caminhos e preenche as tabelas.

Q: O que significa serviço de melhor esforço?
A: Que a rede tenta entregar, mas não garante entrega, ordem, prazo nem banda.

Q: Um host alcança vizinhos da sub-rede, mas nada fora dela. Qual a suspeita principal?
A: Gateway padrão ausente ou incorreto.
