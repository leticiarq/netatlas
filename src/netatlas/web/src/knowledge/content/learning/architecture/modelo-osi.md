---
title: Modelo OSI
summary: As sete camadas do modelo de referência OSI, o que cada uma resolve, suas unidades de dados e por que ele continua útil mesmo sem ser implementado à risca.
order: 1
level: Iniciante
keywords:
  [
    osi,
    camadas,
    layers,
    modelo de referência,
    iso,
    camada 1,
    camada 2,
    camada 3,
    camada 4,
    camada 7,
    sessão,
    apresentação,
  ]
protocols: [ethernet, ipv4, tcp, udp, http, tls]
labs: [osi, encapsulation]
tools: [packets]
refs: [kurose, bonaventure, netacad-essentials, rfc1122]
---

## Definição

O **modelo OSI** (Open Systems Interconnection) é um **modelo de referência** publicado pela ISO nos anos 1980. Ele divide a comunicação em sete camadas, cada uma oferecendo um **serviço** à camada de cima e usando o serviço da camada de baixo.

O OSI não é um protocolo nem uma pilha que se instala: é um vocabulário para organizar funções. A Internet usa a pilha TCP/IP, mas termos como "problema de camada 2" ou "firewall de camada 7" vêm do OSI.

## Que problema a divisão em camadas resolve

Projetar de uma vez tudo o que é preciso para levar uma mensagem de um aplicativo a outro, através de cabos, rádio, roteadores e falhas, seria inviável. Com camadas:

- Cada camada resolve um problema bem delimitado.
- Uma camada pode mudar sem afetar as outras, desde que mantenha o serviço — trocar o cabo pelo Wi-Fi não exige mudar o navegador.
- Fica mais fácil diagnosticar: testa-se de baixo para cima.

O custo é alguma repetição (várias camadas podem detectar erros) e cabeçalhos extras.

## As sete camadas

Selecione uma camada no diagrama para ver responsabilidades, protocolos e equipamentos.

::: diagram layers

| Nº  | Camada       | Responsabilidade                                                | Unidade de dados                  | Exemplos                                       |
| --- | ------------ | --------------------------------------------------------------- | --------------------------------- | ---------------------------------------------- |
| 7   | Aplicação    | Serviços usados pelas aplicações                                | mensagem                          | HTTP, DNS, SMTP                                |
| 6   | Apresentação | Representação dos dados: codificação, compressão, cifragem      | mensagem                          | conjuntos de caracteres, formatos de dados     |
| 5   | Sessão       | Diálogo entre aplicações: abertura, sincronização, encerramento | mensagem                          | pontos de verificação em transferências longas |
| 4   | Transporte   | Comunicação fim a fim entre processos                           | segmento (TCP) ou datagrama (UDP) | TCP, UDP                                       |
| 3   | Rede         | Endereçamento lógico e roteamento entre redes                   | pacote (datagrama IP)             | IPv4, IPv6, ICMP                               |
| 2   | Enlace       | Entrega de quadros entre nós vizinhos                           | quadro                            | Ethernet, Wi-Fi                                |
| 1   | Física       | Transmissão de bits como sinais                                 | bit                               | cabos, fibra, rádio                            |

## Camadas de cima e camadas de baixo

As camadas 1 a 3 existem em todos os nós do caminho: switches atuam até a camada 2 e roteadores até a 3. As camadas 4 a 7 existem apenas nos **sistemas finais** — por isso são chamadas de fim a fim. Um roteador comum não olha portas nem conteúdo; firewalls e balanceadores que olham são exceções projetadas para isso.

## Sessão e apresentação na prática

Na pilha TCP/IP não há camadas separadas de sessão e apresentação: essas funções ficam a cargo da própria aplicação ou de bibliotecas que ela usa. O TLS, por exemplo, cifra dados (função que o OSI chamaria de apresentação) e mantém sessões (função de sessão), mas costuma ser descrito como uma camada entre transporte e aplicação.

## Comunicação entre camadas

Duas regras organizam o modelo:

1. **Comunicação vertical:** dentro de um host, cada camada entrega dados à de baixo ao enviar e à de cima ao receber.
2. **Comunicação horizontal (par a par):** cada camada conversa logicamente com a camada correspondente do outro lado, por meio do seu cabeçalho. O cabeçalho TCP escrito pelo transporte do cliente só é lido pelo transporte do servidor.

Esse processo de acrescentar cabeçalhos é o [encapsulamento](#learning/architecture/encapsulamento).

## Exemplo de diagnóstico por camadas

Um usuário não consegue abrir um site. Verificando de baixo para cima:

1. Física: o cabo está conectado? O Wi-Fi está associado?
2. Enlace: a interface tem link? O switch aprendeu o MAC?
3. Rede: o host tem IP e gateway? O gateway responde?
4. Transporte: a porta 443 do servidor aceita conexão?
5. Aplicação: o DNS resolve o nome? O servidor responde com status 200?

::: lab osi

## Relação com cibersegurança

Ataques e defesas costumam ser descritos por camada: interceptação física (1), falsificação de ARP (2), falsificação de IP (3), inundação de SYN (4), injeção em aplicações web (7). Uma defesa em camada baixa não protege contra ataques em camadas altas: um firewall que só filtra portas não detecta uma injeção SQL dentro de HTTPS permitido.

## Erros comuns

- **"Toda rede implementa as sete camadas."** A Internet usa TCP/IP; o OSI é referência.
- **"Switch é sempre camada 2."** Existem switches de camada 3, que também roteiam.
- **"TLS é camada 6."** É uma simplificação comum, mas o TLS não se encaixa perfeitamente em nenhuma camada OSI.

## Perguntas de revisão

Q: Em quais camadas um roteador atua?
A: Física, enlace e rede (1 a 3).

Q: Qual é a unidade de dados da camada de enlace?
A: O quadro (frame).

Q: Por que as camadas 4 a 7 são chamadas de fim a fim?
A: Porque só são processadas nos sistemas finais, não nos equipamentos intermediários.
