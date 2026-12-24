---
title: Arquitetura cliente-servidor e peer-to-peer
summary: Os dois grandes modelos de organização de aplicações em rede, como cada um se comporta ao crescer e onde aparecem no dia a dia.
order: 3
level: Iniciante
keywords:
  [
    cliente,
    servidor,
    client,
    server,
    p2p,
    peer-to-peer,
    par a par,
    arquitetura,
    híbrida,
    data center,
  ]
protocols: [http, dns, dhcp, quic]
labs: [http, real-http]
tools: [services]
refs: [kurose, bonaventure, rfc9110]
---

## Definição

A **arquitetura de uma aplicação** descreve como suas partes se distribuem entre os hosts. Ela é diferente da arquitetura da rede (camadas e protocolos): é uma escolha de quem desenvolve a aplicação. Há dois modelos básicos e muitas combinações deles.

- **Cliente-servidor:** um host sempre ligado, o **servidor**, atende pedidos de muitos **clientes**. Clientes não falam diretamente entre si.
- **Peer-to-peer (P2P, par a par):** hosts comuns, os **pares**, comunicam-se diretamente e cada um pode pedir e oferecer recursos.

## Cliente-servidor

O servidor tem endereço fixo e conhecido (normalmente acessado por um nome DNS) e fica disponível continuamente. O cliente inicia a comunicação; o servidor espera em uma porta conhecida.

Exemplos: Web (navegador e servidor HTTP), correio eletrônico, DNS, DHCP, bancos de dados.

Quando a demanda cresce, um único servidor não basta. A solução é o **data center**: milhares de servidores atrás de balanceadores de carga, apresentando-se ao cliente como um único serviço. Ver [Balanceamento e proxy reverso](#learning/modern-networks/balanceamento-e-proxy-reverso).

## Peer-to-peer

Os pares ficam ligados de forma intermitente e mudam de endereço. Cada par que consome um arquivo também pode redistribuí-lo, por isso a capacidade do sistema cresce junto com o número de participantes — a chamada **autoescalabilidade**.

Exemplos: distribuição de arquivos (BitTorrent), algumas aplicações de chamadas de voz e vídeo, atualizações distribuídas entre computadores da mesma rede.

Desafios: pares atrás de NAT são difíceis de alcançar, a disponibilidade é imprevisível e é mais difícil garantir segurança e integridade dos dados, pois não há uma autoridade central.

## Comparação

| Critério               | Cliente-servidor               | Peer-to-peer                     |
| ---------------------- | ------------------------------ | -------------------------------- |
| Quem fornece o serviço | Servidores dedicados           | Os próprios participantes        |
| Endereço do provedor   | Fixo e conhecido               | Variável                         |
| Escalabilidade         | Exige ampliar servidores       | Cresce com o número de pares     |
| Controle e auditoria   | Centralizados                  | Distribuídos, mais difíceis      |
| Ponto único de falha   | Sim, se não houver redundância | Não, mas depende de pares ativos |
| Exemplo                | Site de notícias               | Compartilhamento de arquivos     |

### Tempo de distribuição: um exemplo numérico

Suponha um arquivo de F bits entregue a N clientes. No modelo cliente-servidor, o servidor precisa enviar N cópias; com taxa de upload u, leva pelo menos N × F / u. Com N = 100, F = 1 Gbit e u = 100 Mbit/s, são pelo menos 1000 s. No P2P, os pares também enviam partes do arquivo, então o tempo mínimo cresce muito mais devagar com N. Kurose e Ross deduzem essas expressões em detalhe.

## Modelos híbridos

Muitas aplicações misturam os dois: um servidor central autentica usuários e informa quem está online, e a mídia de uma chamada flui diretamente entre os participantes quando a rede permite. Se não permitir, um servidor de retransmissão intermedeia.

## Comunicação entre processos

Em ambos os modelos, quem conversa são **processos**, não computadores. O processo que inicia é o cliente daquela comunicação; o que espera ser contatado é o servidor. Mesmo no P2P, em cada troca há um lado que inicia. Processos enviam e recebem mensagens por **sockets**, identificados pelo endereço IP e pela porta. Ver [Serviços da camada de transporte](#learning/transport/servicos-de-transporte).

## Relação com cibersegurança

- No cliente-servidor, o servidor concentra dados e é alvo preferencial; precisa de atualização, controle de acesso e monitoramento.
- No P2P, o risco está em receber conteúdo de pares desconhecidos e em expor o próprio host a conexões de entrada.
- Um serviço que escuta numa porta está acessível, mas isso não significa que seja vulnerável: a exposição é um fato; a vulnerabilidade depende do software e da configuração.

## Aplicação no NetAtlas

O NetAtlas é ele mesmo uma aplicação cliente-servidor: o navegador é o cliente e a API local é o servidor. A ferramenta **Serviços e protocolos** testa servidores HTTP, TLS, DNS e portas TCP de destinos autorizados.

## Perguntas de revisão

Q: Por que se diz que o P2P é autoescalável?
A: Porque cada novo participante consome recursos, mas também passa a oferecê-los, aumentando a capacidade total do sistema.

Q: Num aplicativo de chamadas, o login passa por um servidor e o áudio vai direto entre os participantes. Que arquitetura é essa?
A: Híbrida: cliente-servidor para controle e P2P para a mídia.

Q: O que identifica um processo na rede?
A: O endereço IP do host combinado com o número de porta usado pelo socket.
