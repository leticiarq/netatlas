---
title: Um servidor não responde
summary: Como distinguir servidor desligado, filtro de rede, serviço parado e problema de rota sem tirar conclusões além da evidência.
order: 103
keywords:
  [
    servidor não responde,
    sem resposta,
    timeout,
    host inacessível,
    ping falha,
    fora do ar,
  ]
articles:
  [
    network/icmp,
    transport/conexao-tcp,
    security/firewalls-e-segmentacao,
    network/roteamento,
  ]
labs: [firewall, tcp-handshake, real-icmp, real-tcp]
tools: [latency, services, routes, devices]
---

## Sintoma

Um servidor autorizado não responde a ping ou o serviço dele não abre.

## Hipóteses

- O servidor está desligado ou sem rede.
- Um firewall descarta ICMP ou a porta do serviço.
- O serviço parou, mas o sistema continua ativo.
- Não existe rota entre o NetAtlas e o servidor.

## Passo a passo no NetAtlas

1. Em [Latência e perda](#latency), faça um ping ao IP.
2. Mesmo sem resposta ICMP, teste em [Serviços e protocolos](#services) uma porta TCP que o servidor deveria atender.
3. Se o servidor está na mesma rede local, atualize [Dispositivos](#devices) depois do teste e veja se o IP aparece com um MAC: isso indica que ele respondeu ao ARP ou NDP.
4. Em [Rotas](#routes), observe até onde o caminho avança.

## Como interpretar

| Ping         | TCP          | Leitura                                       |
| ------------ | ------------ | --------------------------------------------- |
| Responde     | Conecta      | Host e serviço disponíveis                    |
| Responde     | Recusado     | Host ativo; serviço parado ou em outra porta  |
| Responde     | Sem resposta | Porta filtrada                                |
| Sem resposta | Conecta      | ICMP filtrado; host ativo                     |
| Sem resposta | Recusado     | Host ativo com ICMP filtrado                  |
| Sem resposta | Sem resposta | Inconclusivo: desligado, filtrado ou sem rota |

Nunca conclua que o equipamento está desligado só porque ele não respondeu ao ping.
