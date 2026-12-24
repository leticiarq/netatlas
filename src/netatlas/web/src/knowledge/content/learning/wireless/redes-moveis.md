---
title: Redes móveis — conceitos de 4G e 5G
summary: Como funcionam as redes celulares — células, estações base, núcleo, mobilidade e handover — e o que muda do 4G para o 5G, sem exageros de marketing.
order: 4
level: Intermediário
keywords:
  [
    rede móvel,
    mobile network,
    celular,
    cellular,
    4g,
    lte,
    5g,
    nr,
    estação base,
    base station,
    enodeb,
    gnb,
    célula,
    cell,
    handover,
    núcleo,
    core,
    sim,
    apn,
    latência,
    network slicing,
    fatiamento,
    mmwave,
  ]
protocols: [ipv4, ipv6]
labs: [performance]
tools: [latency]
refs: [3gpp-5g, kurose]
---

## Visão geral

Uma rede móvel oferece acesso à Internet a dispositivos em movimento, cobrindo grandes áreas com **células**: regiões atendidas por uma **estação base** com antenas. As especificações são do **3GPP**; os nomes "4G" e "5G" se referem a gerações dessas especificações (LTE e NR, respectivamente).

## Componentes

| Parte                    | Função                                                          | Nome no 4G / 5G |
| ------------------------ | --------------------------------------------------------------- | --------------- |
| Equipamento do usuário   | Celular, modem, dispositivo IoT, com SIM                        | UE              |
| Rede de acesso por rádio | Estações base que se comunicam com os dispositivos              | eNodeB / gNB    |
| Núcleo da rede           | Autenticação, mobilidade, sessões de dados e ligação à Internet | EPC / 5GC       |

O SIM guarda a identidade do assinante e chaves usadas na **autenticação mútua**: a rede autentica o dispositivo e o dispositivo autentica a rede.

## Como os dados chegam à Internet

Para o usuário, o celular parece ter uma conexão IP direta. Internamente, o núcleo cria uma **sessão de dados** e transporta os pacotes por **túneis** entre a estação base e o gateway do núcleo, que é o ponto de saída para a Internet. Quando o usuário se move, só a ponta do túnel na rede de acesso muda; o endereço IP do dispositivo permanece.

Muitas operadoras aplicam **NAT de operadora** (CGNAT) ao tráfego IPv4 e oferecem IPv6 nativo.

## Mobilidade e handover

Quando o dispositivo se afasta de uma célula e se aproxima de outra, a rede executa um **handover**: a sessão passa à nova estação base, coordenada pelo núcleo, sem derrubar as conexões. Em células pequenas e em alta velocidade, handovers são frequentes e podem causar picos de latência e perdas breves.

## Do 4G ao 5G

| Aspecto           | 4G (LTE)                             | 5G (NR)                                                                   |
| ----------------- | ------------------------------------ | ------------------------------------------------------------------------- |
| Faixas            | Abaixo de 6 GHz                      | Abaixo de 6 GHz e ondas milimétricas (dezenas de GHz)                     |
| Canais            | Até 20 MHz por portadora, agregáveis | Canais bem mais largos                                                    |
| Latência no rádio | Dezenas de ms                        | Projeto permite poucos ms em cenários específicos                         |
| Núcleo            | EPC                                  | 5GC, baseado em serviços e virtualizado                                   |
| Novidades         | —                                    | Fatiamento de rede (slicing), suporte a grande número de dispositivos IoT |

Cuidados ao interpretar:

- As taxas e latências máximas são de cenários ideais; a experiência real depende da faixa, da distância à antena e da carga da célula.
- **Ondas milimétricas** oferecem altíssima capacidade, mas alcance curto e baixa penetração em obstáculos.
- Muitas implantações iniciais de 5G usam o núcleo do 4G ("não autônomo").
- A latência de ponta a ponta inclui o caminho na Internet, que o rádio não elimina.

## Fatiamento de rede

O 5G permite criar **fatias** lógicas sobre a mesma infraestrutura, cada uma com características próprias (por exemplo, baixa latência para uma aplicação industrial, alta capacidade para vídeo). É uma aplicação de virtualização e redes definidas por software ao ambiente móvel.

## Relação com cibersegurança

- A autenticação mútua e a cifragem no rádio protegem contra escutas simples, mas não substituem a cifragem fim a fim.
- Estações base falsas foram usadas para forçar dispositivos a gerações mais antigas e menos protegidas; o 5G reforça a proteção de identificadores do assinante.
- Atrás de CGNAT, o dispositivo não recebe conexões de entrada.

## Aplicação no NetAtlas

Se o servidor do NetAtlas estiver numa rede móvel, **Latência e perda** mostrará RTT maior e mais variável do que numa rede cabeada, sobretudo durante handovers.

## Perguntas de revisão

Q: O que é handover?
A: A transferência da conexão de um dispositivo de uma estação base para outra, sem derrubar a sessão.

Q: Por que as ondas milimétricas do 5G têm alcance curto?
A: Porque frequências muito altas sofrem grande atenuação com a distância e com obstáculos.

Q: O 5G garante baixa latência até qualquer servidor da Internet?
A: Não. Ele reduz a latência no rádio, mas o restante do caminho continua contribuindo.
