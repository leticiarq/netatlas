---
title: Analisar o tráfego de uma rede
summary: Como obter uma captura autorizada e examinar protocolos, endereços e portas na Análise de pacotes.
order: 109
keywords:
  [
    analisar tráfego,
    captura,
    pcap,
    wireshark,
    tcpdump,
    pacotes,
    protocolo,
    investigar,
  ]
articles:
  [
    architecture/encapsulamento,
    security/ids-ips-e-monitoramento,
    transport/tcp-vs-udp,
  ]
labs: [encapsulation, real-pcap, real-capture]
tools: [packets, dashboard]
---

## Situação

Você quer entender que protocolos circulam em um trecho da rede ou investigar uma conversa específica.

## Passo a passo

1. Obtenha autorização para capturar naquele ponto da rede. Capturas podem conter dados pessoais.
2. Gere um arquivo no formato PCAP clássico com enlace Ethernet, usando uma ferramenta autorizada (a CLI do NetAtlas oferece um helper restrito de captura de SYN IPv4 sem payload). Mantenha o arquivo abaixo de 1.125.000 bytes.
3. Em [Análise de pacotes](#packets), importe o arquivo sem filtros para ver as **Estatísticas por protocolo**.
4. Refine com **Protocolo**, **Filtro de IP literal** e **Filtro de porta** para isolar uma conversa.
5. Use **Inspecionar cabeçalhos** para ver os campos de cada camada.

## Como interpretar

Proporções de protocolo dão uma visão geral; conversas inesperadas merecem investigação, não conclusão imediata. Conteúdo protegido por TLS aparece como dados cifrados: a análise mostra endereços, portas e tamanhos, não o conteúdo.

## Cuidados

Guarde capturas com o mesmo cuidado de dados sensíveis, apague-as quando não forem mais necessárias e não as compartilhe.
