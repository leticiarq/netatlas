---
title: Análise de pacotes
summary: Importação de um arquivo PCAP Ethernet clássico, com filtros por protocolo, IP e porta e estatísticas por protocolo.
order: 17
tool: packets
keywords:
  [
    pacotes,
    pcap,
    captura,
    análise,
    cabeçalhos,
    filtro,
    protocolo,
    wireshark,
    tcpdump,
  ]
articles:
  [
    architecture/encapsulamento,
    architecture/unidades-de-dados,
    security/ids-ips-e-monitoramento,
  ]
labs: [encapsulation, real-pcap, real-capture]
tools: [dashboard, history]
---

## Para que serve

Lê um arquivo de captura já existente e mostra os cabeçalhos de cada pacote, camada por camada. A interface web não captura tráfego: gere o arquivo com uma ferramenta autorizada e importe-o.

## Passo a passo

1. Em **Arquivo PCAP (até 1.125.000 bytes)**, selecione um arquivo no formato PCAP clássico com enlace Ethernet. O formato pcapng não é aceito.
2. Defina **Máximo de pacotes examinados** (1 a 1000).
3. Opcionalmente, escolha um **Protocolo** (Ethernet, ARP, IPv4, IPv6, ICMP, TCP, UDP ou DNS), um **Filtro de IP literal** e um **Filtro de porta**. Os filtros são campos simples, não expressões de filtro do Wireshark.
4. Clique em **Analisar arquivo**.

## Como interpretar

- **Pacotes examinados** e **Pacotes após filtros** mostram quanto do arquivo foi lido e quanto sobrou após os filtros.
- **Cabeçalhos malformados** indica pacotes truncados ou que não seguem o formato esperado.
- Em **Pacotes retornados pelo motor**, a coluna **Camadas** mostra o encapsulamento; **Inspecionar cabeçalhos** abre os campos de cada camada.
- **Estatísticas por protocolo** resume a distribuição, que também aparece no Painel.

## Cuidados

Capturas podem conter senhas, conteúdos e endereços pessoais. Importe somente arquivos de redes próprias ou autorizadas e não compartilhe capturas privadas.
