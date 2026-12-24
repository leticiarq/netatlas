---
title: Como funciona a Internet
summary: A Internet como rede de redes — borda, núcleo, provedores em camadas, pontos de troca de tráfego e o papel dos padrões abertos.
order: 2
level: Iniciante
keywords:
  [
    internet,
    isp,
    provedor,
    ixp,
    ptt,
    borda,
    núcleo,
    edge,
    core,
    rede de redes,
    sistema autônomo,
    as,
  ]
protocols: [ipv4, ipv6, bgp, dns, tcp]
labs: [routing, real-traceroute]
tools: [routes, diagnostics]
refs: [kurose, bonaventure, rfc1122, rfc4271, ietf-datatracker]
---

## Uma rede de redes

A **Internet** não é uma rede única controlada por uma empresa. Ela é a interligação de dezenas de milhares de redes independentes — de universidades, empresas, provedores de acesso e operadoras de longa distância — que concordam em usar o mesmo conjunto de protocolos, centrado no **IP** (Internet Protocol). Cada uma dessas redes administradas por uma única organização, com uma política de roteamento própria, é chamada de **sistema autônomo** (AS).

Duas visões ajudam a entender o todo:

- **Visão de componentes:** hosts, enlaces, roteadores e switches, todos falando protocolos comuns.
- **Visão de serviços:** uma infraestrutura que oferece às aplicações a entrega de dados entre processos em quaisquer dois hosts, por meio de uma interface de programação (os sockets).

## Borda, acesso e núcleo

| Parte          | Função                                               | Exemplos                                                             |
| -------------- | ---------------------------------------------------- | -------------------------------------------------------------------- |
| Borda          | Onde ficam os sistemas finais e as aplicações        | computadores, celulares, servidores em data centers                  |
| Rede de acesso | Liga a borda ao primeiro roteador do provedor        | fibra até a casa (FTTH), cabo coaxial, DSL, 4G/5G, Wi-Fi corporativo |
| Núcleo         | Malha de roteadores que interliga as redes de acesso | backbones de operadoras, enlaces submarinos                          |

O núcleo usa **comutação de pacotes**: cada roteador recebe um pacote inteiro, consulta sua tabela de encaminhamento e o transmite pelo enlace de saída adequado (armazena e encaminha). Não existe reserva de recursos de ponta a ponta, o que explica por que o desempenho varia com o volume de tráfego.

## Provedores organizados em camadas

Nenhum provedor alcança todos os destinos sozinho. A estrutura que se formou é aproximadamente hierárquica:

1. **Provedores de acesso** atendem residências e empresas.
2. **Provedores regionais** agregam vários provedores de acesso.
3. **Provedores de trânsito global** (às vezes chamados de "tier 1") interligam regiões e países.

Um provedor menor paga a um maior pelo **trânsito**, isto é, pela entrega de tráfego para o restante da Internet. Provedores de porte semelhante costumam fazer **peering**: trocam tráfego entre seus próprios clientes sem cobrança, o que reduz custo e latência.

Os **pontos de troca de tráfego** (IXP, ou PTT no Brasil) são locais onde muitas redes se interconectam num mesmo switch para fazer peering. Grandes provedores de conteúdo também mantêm redes próprias e servidores próximos dos usuários, o que encurta o caminho entre quem pede e quem serve.

## Como um pacote atravessa a Internet

Ao acessar um site hospedado em outro país, o pacote sai do seu dispositivo, passa pelo roteador doméstico, pela rede de acesso do provedor, por roteadores regionais e possivelmente por um ponto de troca, até alcançar o AS do destino. Entre ASes, a escolha do caminho é feita pelo **BGP**, que leva em conta políticas comerciais e não apenas a menor distância. Dentro de cada AS, protocolos como OSPF escolhem o melhor caminho técnico.

Você pode observar parte desse caminho com um traceroute: cada linha corresponde a um roteador que respondeu ao fim do TTL.

::: experiment traceroute

## Quem define as regras

Os protocolos da Internet são padronizados de forma aberta. A **IETF** publica as especificações como **RFCs**; a **IANA** coordena identificadores únicos, como números de protocolo, portas e blocos de endereços; os **registros regionais** (como o LACNIC, na América Latina) distribuem endereços IP e números de AS. Padrões de enlace, como Ethernet e Wi-Fi, vêm do **IEEE**. O artigo [Protocolos e padrões](#learning/fundamentals/protocolos-e-padroes) explica esse ecossistema.

## Internet, intranet e extranet

| Termo    | Significado                                                                                          |
| -------- | ---------------------------------------------------------------------------------------------------- |
| Internet | A rede pública mundial de redes interligadas por IP                                                  |
| Intranet | Rede privada de uma organização que usa as mesmas tecnologias (IP, HTTP, DNS) para serviços internos |
| Extranet | Parte da intranet aberta, de forma controlada, a parceiros externos, como fornecedores               |

A diferença não é tecnológica, e sim de **quem tem acesso**.

## Relação com cibersegurança

Como não existe controle central, a segurança da Internet depende de cada rede. Erros ou ataques no BGP podem desviar tráfego de regiões inteiras; servidores DNS mal configurados podem ser usados para amplificar ataques. Por isso práticas como filtragem de rotas, validação de origem e criptografia fim a fim (TLS) são tão importantes.

## Aplicação no NetAtlas

- **Rotas** mostra o caminho até um destino autorizado salto a salto.
- **Conectividade** testa se um destino responde e quanto tempo leva.

Lembre que muitos roteadores do núcleo não respondem a sondagens: linhas com asterisco no traceroute não significam necessariamente falha.

## Erros comuns

- **"A Internet tem um centro."** Não tem; é descentralizada por construção.
- **"O caminho mais curto é sempre o usado."** Entre provedores, decisões comerciais pesam mais que a distância.
- **"Todos os pacotes de uma conexão seguem o mesmo caminho."** Em geral seguem, mas a rede não garante isso; rotas podem mudar no meio da conexão.

## Perguntas de revisão

Q: Qual a diferença entre trânsito e peering?
A: No trânsito, um provedor paga a outro para alcançar toda a Internet; no peering, duas redes trocam tráfego apenas entre seus clientes, normalmente sem cobrança.

Q: Que protocolo escolhe caminhos entre sistemas autônomos?
A: O BGP (Border Gateway Protocol), que considera políticas de cada rede além de atributos de caminho.

Q: Uma intranet usa protocolos diferentes da Internet?
A: Não. Usa as mesmas tecnologias; a diferença é o acesso restrito à organização.
