---
title: O que é uma rede de computadores
summary: Definição de rede, sistemas finais, enlaces, comutadores e protocolos — os quatro elementos que aparecem em toda rede, da doméstica à Internet.
order: 1
level: Iniciante
keywords:
  [
    rede,
    network,
    host,
    sistema final,
    end system,
    enlace,
    link,
    nó,
    node,
    protocolo,
  ]
protocols: [ethernet, ipv4, tcp, http]
labs: [osi, real-discovery]
tools: [devices, dashboard]
refs: [kurose, bonaventure, netacad-essentials, rfc1122]
---

## Definição

Uma **rede de computadores** é um conjunto de dispositivos autônomos que trocam dados entre si por meio de enlaces de comunicação, seguindo regras combinadas chamadas **protocolos**. "Autônomo" significa que cada dispositivo tem processamento próprio: um terminal burro ligado a um computador central não forma, sozinho, uma rede no sentido moderno.

Toda rede, por menor que seja, combina quatro elementos:

| Elemento                | O que é                                                                | Exemplos                                           |
| ----------------------- | ---------------------------------------------------------------------- | -------------------------------------------------- |
| Sistemas finais (hosts) | Dispositivos que executam aplicações e originam ou consomem dados      | notebook, celular, servidor, impressora, câmera IP |
| Enlaces                 | Meios que transportam bits entre dois ou mais nós                      | cabo de par trançado, fibra óptica, rádio Wi-Fi    |
| Comutadores de pacotes  | Equipamentos que recebem dados por um enlace e os encaminham por outro | switch, roteador, ponto de acesso                  |
| Protocolos              | Regras de formato, ordem e ação para cada mensagem trocada             | Ethernet, IP, TCP, HTTP                            |

## Que problema uma rede resolve

Antes das redes, compartilhar dados significava transportar mídia física ou ligar terminais diretamente a um único computador. Isso não escala: cada novo par de dispositivos exigiria um cabo dedicado, e um computador central vira gargalo e ponto único de falha.

Uma rede resolve três problemas ao mesmo tempo:

- **Compartilhamento de recursos:** impressoras, armazenamento e acesso à Internet servem a muitos usuários.
- **Comunicação:** mensagens, voz, vídeo e transações chegam a qualquer participante, não apenas ao vizinho direto.
- **Distribuição do trabalho:** serviços podem rodar em vários computadores, o que melhora desempenho e tolerância a falhas.

## Sistemas finais e hosts

Os termos **sistema final** e **host** são sinônimos: designam o dispositivo na borda da rede, onde as aplicações executam. Kurose e Ross chamam esse conjunto de **borda da rede**, em oposição ao **núcleo da rede**, formado pelos roteadores que interligam as bordas.

Um host pode ter papéis diferentes conforme a aplicação. O mesmo notebook é **cliente** quando abre um site e **servidor** quando compartilha uma pasta com a impressora da casa. O papel depende do software em execução, não do hardware.

## Como os dados percorrem a rede

A maioria das redes atuais é de **comutação de pacotes**: a mensagem da aplicação é dividida em blocos menores (pacotes), cada um com um cabeçalho que diz de onde vem e para onde vai. Cada equipamento intermediário lê o cabeçalho, decide o próximo enlace e repassa o pacote.

1. A aplicação produz uma mensagem, por exemplo uma requisição HTTP.
2. O sistema operacional acrescenta cabeçalhos de transporte, de rede e de enlace.
3. A placa de rede converte os bits em sinais e os envia pelo meio físico.
4. Switches e roteadores encaminham o pacote salto a salto.
5. O host de destino retira os cabeçalhos na ordem inversa e entrega a mensagem à aplicação.

Esse processo de acrescentar e retirar cabeçalhos chama-se encapsulamento e é tema de [Encapsulamento e desencapsulamento](#learning/architecture/encapsulamento).

::: diagram topology

## Protocolos: a linguagem combinada

Um protocolo define **formato** (quais campos cada mensagem tem), **ordem** (quem fala primeiro e o que responder) e **ações** (o que fazer ao receber cada mensagem ou quando algo dá errado, como um tempo esgotado). Sem protocolos comuns, dois equipamentos de fabricantes diferentes não se entenderiam.

Comparação cotidiana: ao telefonar, você diz "alô", espera a resposta, se identifica e só então faz o pedido. Se ninguém responde, você desliga e tenta depois. Isso é um protocolo humano — formato, ordem e ação diante de falhas.

## Tamanhos e alcances

As redes costumam ser classificadas pelo alcance geográfico: PAN (pessoal), LAN (local), MAN (metropolitana) e WAN (de longa distância). A Internet é uma **rede de redes**: milhões de redes independentes interligadas por roteadores e por acordos entre provedores. O artigo [Tipos de redes](#learning/fundamentals/tipos-de-redes) detalha cada categoria.

## Relação com cibersegurança

Cada elemento da definição é também uma superfície de ataque: hosts podem estar desatualizados, enlaces sem fio podem ser escutados, comutadores mal configurados podem misturar redes que deveriam estar separadas e protocolos antigos podem transmitir senhas sem cifra. Conhecer a rede é o primeiro passo para defendê-la, e por isso o inventário de dispositivos é uma prática básica de segurança.

## Aplicação no NetAtlas

A ferramenta **Dispositivos** do NetAtlas monta um inventário passivo: lista os vizinhos que o servidor observou no cache ARP/NDP, com endereços IP e MAC — sistemas finais e roteadores do mesmo enlace. Ela não faz varredura, então só aparece quem trocou tráfego recentemente com o servidor. O **Painel** resume o estado dos alvos monitorados. Use o experimento abaixo para ver uma rede real que você administra.

::: experiment discovery

## Erros comuns

- **Achar que Internet e Web são a mesma coisa.** A Web é uma aplicação (páginas acessadas por HTTP) que roda sobre a Internet, a infraestrutura de redes interligadas.
- **Achar que "servidor" é um tipo de máquina.** Servidor é um papel de software; qualquer host pode exercê-lo.
- **Achar que todo dispositivo que não aparece numa varredura está desligado.** Muitos dispositivos ignoram de propósito pacotes de sondagem.

## Perguntas de revisão

Q: Quais são os quatro elementos presentes em toda rede de computadores?
A: Sistemas finais (hosts), enlaces, comutadores de pacotes e protocolos.

Q: Um celular que compartilha a conexão com um notebook é cliente ou servidor?
A: Os dois papéis podem coexistir: ele age como roteador e servidor DHCP para o notebook e, ao mesmo tempo, como cliente quando o usuário navega.

Q: Por que comutação de pacotes escala melhor do que ligar cada par de computadores com um cabo?
A: Porque os enlaces são compartilhados: N computadores precisariam de N × (N − 1) / 2 cabos dedicados, enquanto com comutação basta ligar cada um a um equipamento de comutação.
