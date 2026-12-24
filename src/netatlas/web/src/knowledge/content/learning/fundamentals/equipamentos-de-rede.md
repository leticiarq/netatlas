---
title: Equipamentos de rede
summary: Placas de rede, hubs, switches, roteadores, gateways, pontos de acesso, modems e firewalls — o que cada um faz e em que camada atua.
order: 5
level: Iniciante
keywords:
  [
    switch,
    roteador,
    router,
    gateway,
    hub,
    access point,
    ponto de acesso,
    ap,
    modem,
    nic,
    placa de rede,
    firewall,
    bridge,
    ponte,
  ]
protocols: [ethernet, arp, ipv4]
labs: [arp, routing, real-discovery]
tools: [devices, routes]
refs: [kurose, netacad-essentials, ieee-8023, ieee-80211, rfc1122]
---

## Por que distinguir os equipamentos

Na loja, muitos produtos se chamam "roteador", mas fazem várias funções ao mesmo tempo. Separar cada função ajuda a diagnosticar problemas: se dois computadores da mesma sala se falam e nenhum alcança a Internet, o problema está numa função diferente daquela que falha quando nem os vizinhos se enxergam.

## Visão geral

| Equipamento          | Camada principal | Usa para decidir | Função                                                    |
| -------------------- | ---------------- | ---------------- | --------------------------------------------------------- |
| Placa de rede (NIC)  | Física e enlace  | —                | Converte quadros em sinais e vice-versa; tem endereço MAC |
| Hub (obsoleto)       | Física           | nada             | Repete cada bit para todas as portas                      |
| Switch               | Enlace           | endereço MAC     | Encaminha quadros só para a porta do destino              |
| Ponto de acesso (AP) | Enlace           | endereço MAC     | Liga clientes Wi-Fi à rede cabeada                        |
| Roteador             | Rede             | endereço IP      | Encaminha pacotes entre redes diferentes                  |
| Modem / ONT          | Física           | —                | Adapta o sinal ao meio do provedor (cabo, DSL, fibra)     |
| Firewall             | Rede a aplicação | regras           | Permite ou bloqueia tráfego                               |

## Placa de rede

A **NIC** (network interface card) é o ponto de contato do host com o meio. Ela implementa a camada física e boa parte da camada de enlace: monta o quadro, calcula o código de detecção de erros e verifica se o quadro recebido é destinado ao seu **endereço MAC**. Um computador pode ter várias interfaces — cabeada, sem fio e virtuais.

## Hub e switch

O **hub** repetia o sinal para todas as portas: todos os computadores compartilhavam o mesmo meio e as colisões eram frequentes. O **switch** aprende em qual porta cada endereço MAC está (lendo o endereço de origem dos quadros) e passa a enviar cada quadro apenas para a porta certa. Isso elimina colisões em enlaces full-duplex e aumenta muito a capacidade total. Detalhes em [Switches e tabelas MAC](#learning/data-link/switches).

## Roteador e gateway

O **roteador** interliga redes IP diferentes. Ele examina o endereço IP de destino, consulta a tabela de rotas e escolhe a interface de saída. Também decrementa o TTL e descarta pacotes sem rota.

**Gateway** é uma palavra usada em dois sentidos:

- **Gateway padrão (default gateway):** o roteador para onde um host envia tudo o que não pertence à própria sub-rede.
- **Gateway de aplicação:** equipamento ou software que traduz entre protocolos diferentes, como um proxy.

No contexto de configuração de rede, "gateway" quase sempre significa o gateway padrão.

## O roteador doméstico

O aparelho fornecido pelo provedor costuma reunir, numa única caixa:

1. Modem ou ONT, para o meio do provedor.
2. Roteador com NAT, que compartilha um endereço público entre vários dispositivos.
3. Switch de algumas portas.
4. Ponto de acesso Wi-Fi.
5. Servidor DHCP, que distribui endereços.
6. Encaminhador DNS e um firewall simples.

## Ponto de acesso

O **AP** é uma ponte entre o rádio IEEE 802.11 e a Ethernet. Ele não roteia: clientes Wi-Fi e cabeados ligados a ele ficam na mesma rede de enlace, a menos que haja VLANs. Em redes corporativas, muitos APs são gerenciados por um controlador.

## Firewall

O **firewall** aplica uma política de segurança: permite ou nega tráfego conforme endereços, portas, protocolo, estado da conexão e, em produtos mais avançados, o conteúdo. Pode ser um equipamento dedicado, uma função do roteador ou software no próprio host. Ver [Firewalls e segmentação](#learning/security/firewalls-e-segmentacao).

## Exemplo técnico: descobrindo o caminho até o gateway

Num host com endereço 192.0.2.25/24 e gateway 192.0.2.1:

- Destino 192.0.2.40 está na mesma sub-rede: o host descobre o MAC do destino com ARP e envia direto, passando só pelo switch.
- Destino 198.51.100.7 está fora: o host descobre o MAC do gateway com ARP e entrega o pacote ao roteador.

::: lab arp

## Relação com cibersegurança

Equipamentos de rede são alvos valiosos: quem controla um switch ou roteador pode desviar ou copiar tráfego. Boas práticas incluem trocar senhas padrão, manter firmware atualizado, desativar administração remota exposta e restringir o acesso ao plano de gerência.

## Aplicação no NetAtlas

**Dispositivos** lista os vizinhos observados passivamente pelo servidor, com IP e MAC; o fabricante associado ao MAC ajuda a reconhecer roteadores, APs e impressoras. **Rotas** mostra quais roteadores um pacote atravessa.

## Erros comuns

- **"Switch e roteador são a mesma coisa."** Switch decide por MAC dentro de uma rede; roteador decide por IP entre redes.
- **"O AP distribui endereços IP."** Quem distribui é o servidor DHCP, que pode morar no mesmo aparelho, mas é outra função.

## Perguntas de revisão

Q: O que o switch aprende e de onde tira essa informação?
A: Em qual porta está cada endereço MAC, a partir do endereço de origem dos quadros recebidos.

Q: Para onde um host envia um pacote destinado a outra rede?
A: Para o gateway padrão, cujo MAC ele obtém via ARP (IPv4) ou NDP (IPv6).

Q: Por que o hub caiu em desuso?
A: Porque repetia tudo para todas as portas, compartilhando o meio e causando colisões, enquanto o switch isola o tráfego por porta.
