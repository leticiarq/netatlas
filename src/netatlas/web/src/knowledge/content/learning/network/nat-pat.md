---
title: NAT e PAT — tradução de endereços e portas
summary: Como muitos dispositivos com endereços privados compartilham um endereço público, a tabela de tradução, NAT estático, PAT, CGNAT, encaminhamento de portas e os efeitos colaterais.
order: 9
level: Intermediário
keywords:
  [
    nat,
    pat,
    napt,
    tradução de endereços,
    network address translation,
    masquerade,
    port forwarding,
    encaminhamento de portas,
    cgnat,
    nat de operadora,
    endereço privado,
    endereço público,
    tabela de tradução,
  ]
protocols: [ipv4, tcp, udp, ftp]
labs: [nat]
tools: [routes, diagnostics]
refs: [rfc3022, rfc4787, rfc1918, rfc6598, kurose]
---

## O problema

O IPv4 não tem endereços públicos suficientes para todos os dispositivos. Redes domésticas e corporativas usam endereços **privados** (RFC 1918), que não são roteados na Internet. Para que esses dispositivos acessem a Internet, alguém precisa trocar o endereço privado por um público na saída — e desfazer a troca na volta.

## NAT

O **NAT** (Network Address Translation) é feito pelo roteador de borda. Ao enviar um pacote para fora, ele substitui o endereço de origem privado pelo seu endereço público e registra a associação numa **tabela de tradução**. Quando a resposta chega, consulta a tabela e devolve o pacote ao host interno, restaurando o endereço privado como destino.

## PAT (NAPT)

Com um único endereço público para muitos hosts, só o IP não basta para distinguir as conexões. O **PAT** (Port Address Translation), também chamado NAPT, traduz **endereço e porta**:

| Interno (origem)   | Externo (após tradução) | Destino           |
| ------------------ | ----------------------- | ----------------- |
| 192.168.1.10:51000 | 203.0.113.5:40000       | 198.51.100.20:443 |
| 192.168.1.11:51000 | 203.0.113.5:40001       | 198.51.100.20:443 |
| 192.168.1.10:51001 | 203.0.113.5:40002       | 192.0.2.53:53     |

Dois hosts usaram a mesma porta de origem interna (51000); o roteador lhes deu portas externas diferentes. A resposta que chega a 203.0.113.5:40001 vai para 192.168.1.11:51000.

Com 16 bits de porta, um endereço público suporta dezenas de milhares de mapeamentos simultâneos por destino.

::: lab nat

## Tipos de NAT

| Tipo         | Funcionamento                                                      | Uso                                    |
| ------------ | ------------------------------------------------------------------ | -------------------------------------- |
| NAT estático | Um privado sempre mapeado para o mesmo público                     | Servidores internos acessíveis de fora |
| NAT dinâmico | Privados mapeados para um conjunto de públicos, conforme a demanda | Pouco usado hoje                       |
| PAT          | Muitos privados compartilham um público, diferenciados por porta   | Redes domésticas e escritórios         |

## Conexões de fora para dentro

Por padrão, o NAT só cria entradas na tabela para conexões **iniciadas de dentro**. Um pacote não solicitado vindo de fora não tem entrada correspondente e é descartado. Para publicar um serviço interno, configura-se o **encaminhamento de portas** (port forwarding): "conexões a 203.0.113.5:8443 vão para 192.168.1.20:443".

Esse comportamento dá uma proteção indireta, mas **NAT não é firewall**: não inspeciona conteúdo, não aplica política explícita e não protege contra o que os hosts internos iniciam.

## CGNAT

Operadoras sem endereços IPv4 suficientes aplicam NAT também na sua rede: o roteador do cliente recebe um endereço do bloco compartilhado 100.64.0.0/10 e a operadora traduz de novo para um público. Consequência: o cliente não consegue receber conexões de fora, mesmo com encaminhamento de portas configurado em casa.

## Efeitos colaterais

- Quebra o princípio fim a fim: hosts internos não são endereçáveis de fora.
- Protocolos que levam endereços dentro dos dados (FTP ativo, SIP) precisam de auxiliares no NAT.
- Aplicações P2P precisam de técnicas de travessia ou servidores de retransmissão.
- Registros de auditoria precisam guardar porta e horário para identificar o usuário por trás de um IP compartilhado.

O **IPv6**, com endereços abundantes, dispensa o NAT; a proteção vem de firewalls com estado.

## Relação com cibersegurança

Encaminhamentos de porta esquecidos expõem serviços internos. Recursos de configuração automática de portas em roteadores domésticos permitem que qualquer software interno abra portas — convém desativá-los se não forem necessários.

## Aplicação no NetAtlas

O NetAtlas executa diagnósticos a partir do servidor em que está instalado; se ele estiver atrás de NAT, os destinos veem o endereço público do roteador. Em **Rotas**, os primeiros saltos privados costumam ser o roteador local e, com CGNAT, a rede da operadora.

## Perguntas de revisão

Q: Como o PAT diferencia dois hosts internos que acessam o mesmo servidor?
A: Atribuindo a cada conexão uma porta externa diferente no mesmo endereço público.

Q: Por que um servidor atrás de NAT não recebe conexões de fora sem configuração?
A: Porque não há entrada na tabela de tradução para conexões iniciadas de fora; é preciso encaminhamento de portas.

Q: NAT substitui um firewall?
A: Não. Ele dificulta conexões de entrada como efeito colateral, mas não aplica uma política de segurança.
