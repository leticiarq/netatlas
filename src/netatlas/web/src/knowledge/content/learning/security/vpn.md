---
title: VPN — redes privadas virtuais
summary: Como VPNs criam túneis cifrados sobre redes não confiáveis — site a site e acesso remoto, IPsec e VPNs sobre TLS, túnel dividido e o que uma VPN protege e não protege.
order: 6
level: Intermediário
keywords:
  [
    vpn,
    virtual private network,
    rede privada virtual,
    túnel,
    tunnel,
    ipsec,
    ike,
    esp,
    ssl vpn,
    tls vpn,
    wireguard,
    site a site,
    site-to-site,
    acesso remoto,
    remote access,
    split tunneling,
    túnel dividido,
    encapsulamento,
  ]
protocols: [ipv4, ipv6, udp, tls]
labs: [encapsulation]
tools: [routes]
refs: [rfc4301, nist-800-77, cartilha-certbr, kurose]
---

## Definição

Uma **VPN** (Virtual Private Network) cria um **túnel** cifrado através de uma rede não confiável, normalmente a Internet, fazendo com que redes ou dispositivos distantes se comportem como se estivessem numa rede privada.

O túnel é uma forma de **encapsulamento**: pacotes inteiros (com seus cabeçalhos IP internos) são cifrados e colocados dentro de novos pacotes, endereçados entre as pontas do túnel. Ver [Encapsulamento](#learning/architecture/encapsulamento).

```text
| IP externo (gateway A → gateway B) | cabeçalho VPN | [ IP interno | TCP | dados ] cifrados |
```

## Tipos de uso

| Tipo          | Liga                              | Exemplo                                         |
| ------------- | --------------------------------- | ----------------------------------------------- |
| Site a site   | Duas redes inteiras, por gateways | Matriz e filial                                 |
| Acesso remoto | Um dispositivo a uma rede         | Funcionário em casa acessando sistemas internos |

## Tecnologias

| Tecnologia    | Camada               | Características                                                                                                    |
| ------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------ |
| IPsec         | Rede                 | Padrão IETF (RFC 4301); negociação de chaves com IKE; ESP cifra e autentica os pacotes; muito usado em site a site |
| VPN sobre TLS | Transporte/aplicação | Usa TLS, frequentemente na porta 443, que atravessa bem firewalls; comum em acesso remoto                          |
| WireGuard     | Rede, sobre UDP      | Projeto enxuto, com conjunto fixo de algoritmos modernos                                                           |

O IPsec e o WireGuard costumam usar UDP para atravessar NAT. Detalhes de portas variam com a implementação.

## O que uma VPN protege

- O conteúdo entre as pontas do túnel fica cifrado e autenticado: quem está no Wi-Fi do café ou no provedor não lê nem altera.
- Na rede de destino, o usuário remoto recebe um endereço interno e acessa recursos como se estivesse lá — sujeito às regras de firewall da organização.

## O que ela não protege

- O tráfego **depois** do ponto de saída do túnel segue sem a proteção da VPN.
- Um dispositivo comprometido continua comprometido; a VPN pode inclusive levar o problema para dentro da rede corporativa.
- VPN não é anonimato: o provedor da VPN vê o tráfego que sai dela.

## Túnel dividido

No **túnel completo**, todo o tráfego do dispositivo passa pela VPN. No **túnel dividido** (split tunneling), só o tráfego para redes internas vai pelo túnel; o restante sai direto para a Internet. O dividido economiza banda; o completo permite aplicar as políticas da organização a tudo.

## Efeitos na rede

- **MTU:** o cabeçalho extra reduz o espaço útil; MTU mal ajustada causa conexões que abrem mas travam. Ver [MTU e fragmentação](#learning/network/mtu-e-fragmentacao).
- **Latência:** o tráfego faz um desvio até o gateway da VPN.
- **Traceroute:** os saltos dentro do túnel não aparecem; o túnel parece um único salto.
- **Conflito de endereços:** se a rede de casa usa a mesma faixa privada da empresa, o roteamento fica ambíguo.

## Relação com cibersegurança

Gateways de VPN são alvos valiosos, expostos à Internet: devem ser atualizados com prioridade e exigir autenticação forte (de preferência com múltiplos fatores). Registros de conexão ajudam a detectar acessos indevidos. A VPN é uma camada de defesa, não substitui segmentação nem controle de acesso por aplicação.

## Aplicação no NetAtlas

Com uma VPN ativa no servidor do NetAtlas, **Rotas** mostrará o caminho pelo túnel e não o caminho físico, e a latência medida incluirá o desvio até o gateway da VPN. Diagnósticos continuam limitados ao escopo autorizado.

## Perguntas de revisão

Q: O que é encapsulado num túnel IPsec em modo túnel?
A: O pacote IP original inteiro, cifrado e colocado dentro de um novo pacote IP entre os gateways.

Q: Uma VPN protege o tráfego até o site de destino final?
A: Apenas até a saída do túnel; depois disso, a proteção depende de outros mecanismos, como TLS.

Q: Por que uma VPN pode causar problemas de MTU?
A: Porque os cabeçalhos adicionais reduzem o espaço disponível para os dados em cada pacote.
