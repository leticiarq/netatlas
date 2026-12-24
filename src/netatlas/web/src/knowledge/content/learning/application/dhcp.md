---
title: DHCP — configuração automática de endereços
summary: Como um dispositivo recebe IP, máscara, gateway e DNS ao entrar na rede — as quatro mensagens DORA, concessões, renovação, relay e riscos.
order: 3
level: Iniciante
keywords:
  [
    dhcp,
    dynamic host configuration protocol,
    dora,
    discover,
    offer,
    request,
    ack,
    concessão,
    lease,
    escopo,
    pool,
    relay,
    gateway,
    configuração automática,
    apipa,
  ]
protocols: [dhcp, udp, ipv4, arp]
labs: [dhcp, real-interfaces]
tools: [dashboard, devices]
refs: [kurose, rfc2131, rfc2132, rfc9915, rfc3927, rfc5227]
---

## Definição

O **DHCP** (Dynamic Host Configuration Protocol) entrega automaticamente a um host a configuração de rede de que ele precisa: endereço IP, máscara, gateway padrão, servidores DNS e outros parâmetros. A configuração é **emprestada** por um tempo, a **concessão** (lease).

## Que problema resolve

Configurar cada dispositivo à mão é lento e sujeito a erros: endereços duplicados, máscaras erradas, gateway trocado. Em redes onde dispositivos entram e saem o tempo todo (Wi-Fi de escritórios, cafés, casas), seria inviável. O DHCP centraliza a configuração e reaproveita endereços de quem saiu.

## As quatro mensagens (DORA)

::: diagram sequence dhcp

1. **DHCPDISCOVER:** o cliente, ainda sem IP (origem 0.0.0.0), envia em broadcast (destino 255.255.255.255) procurando servidores.
2. **DHCPOFFER:** cada servidor que pode atendê-lo oferece um endereço e os parâmetros.
3. **DHCPREQUEST:** o cliente escolhe uma oferta e a solicita, ainda em broadcast, para que os outros servidores saibam que não foram escolhidos.
4. **DHCPACK:** o servidor confirma. Só a partir daí o cliente pode usar o endereço.

As mensagens usam **UDP**: porta 67 no servidor e 68 no cliente. O cliente pode verificar com ARP se o endereço já está em uso antes de adotá-lo; se estiver, envia DHCPDECLINE.

## Concessão e renovação

| Momento                 | Ação do cliente                                               |
| ----------------------- | ------------------------------------------------------------- |
| T1 (50% da concessão)   | Pede renovação ao mesmo servidor, em unicast                  |
| T2 (87,5% da concessão) | Se não houve resposta, pede a qualquer servidor, em broadcast |
| Fim da concessão        | Para de usar o endereço e recomeça do DISCOVER                |

Com concessão de 8 horas, a renovação começa após 4 horas e a tentativa ampla após 7 horas.

::: lab dhcp

## Escopo, reservas e relay

- **Escopo (pool):** faixa de endereços que o servidor pode distribuir, excluindo os que ficam fixos (gateway, servidores, impressoras).
- **Reserva:** associa sempre o mesmo IP ao mesmo MAC — útil para dispositivos que precisam de endereço previsível sem configuração manual.
- **Relay:** como broadcast não atravessa roteadores, um **agente relay** no roteador repassa as mensagens para um servidor DHCP central, em unicast. Assim um único servidor atende muitas sub-redes.

## Quando o DHCP falha

Sem resposta, muitos sistemas atribuem a si mesmos um endereço **link-local** na faixa 169.254.0.0/16. Ele só funciona para conversar com vizinhos do mesmo enlace. Ver um endereço 169.254.x.x é um forte indício de que o DHCP não respondeu.

## DHCP no IPv6

No IPv6 há duas opções: **SLAAC**, em que o host forma o próprio endereço a partir do prefixo anunciado pelo roteador, e **DHCPv6**, especificado atualmente pela RFC 9915. Muitas redes combinam os dois: SLAAC para endereços e DHCPv6 sem estado para opções como DNS.

## Relação com cibersegurança

- **Servidor DHCP falso:** qualquer host pode responder ofertas e indicar um gateway ou DNS malicioso. Switches gerenciáveis oferecem **DHCP snooping**, que só aceita ofertas vindas de portas confiáveis.
- **Esgotamento do escopo:** um atacante pede endereços com muitos MACs falsos até acabar o pool.
- **Inventário:** os registros de concessão mostram que dispositivos usaram a rede e quando, uma fonte útil para investigação.

## Aplicação no NetAtlas

O **Painel** lista os endereços das interfaces locais; um 169.254.x.x indica falha de DHCP. **Dispositivos** mostra as associações IP/MAC que o servidor observou no cache de vizinhos, útil para ver quais endereços estão em uso.

## Perguntas de revisão

Q: Por que o DHCPREQUEST também é enviado em broadcast?
A: Para que todos os servidores que fizeram oferta saibam qual foi aceita e liberem as demais.

Q: Com concessão de 24 horas, quando o cliente tenta renovar pela primeira vez?
A: Após 12 horas (T1, 50% da concessão).

Q: Como um único servidor DHCP atende várias sub-redes?
A: Por meio de agentes relay nos roteadores, que encaminham as mensagens em unicast ao servidor.
