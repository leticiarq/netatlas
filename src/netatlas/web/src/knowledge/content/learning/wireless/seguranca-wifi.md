---
title: Segurança em redes Wi-Fi — WEP, WPA2 e WPA3
summary: Por que o WEP caiu, como WPA2 e WPA3 protegem o enlace sem fio, modos pessoal e corporativo, redes abertas, pontos de acesso falsos e boas práticas para redes domésticas.
order: 3
level: Intermediário
keywords:
  [
    segurança wifi,
    wpa2,
    wpa3,
    wep,
    psk,
    sae,
    802.1x,
    eap,
    enterprise,
    corporativo,
    pessoal,
    handshake de quatro vias,
    four-way handshake,
    rede aberta,
    owe,
    enhanced open,
    evil twin,
    ap falso,
    wps,
    pmf,
    rede de convidados,
  ]
protocols: [ethernet, dhcp]
labs: [vlan, tls]
tools: [security]
refs: [ieee-80211, wifi-security, cartilha-certbr]
---

## O problema

Num cabo, é preciso acesso físico para ouvir o tráfego. No rádio, basta estar ao alcance. A segurança do Wi-Fi precisa garantir:

- **Controle de acesso:** só quem tem credencial entra na rede.
- **Confidencialidade e integridade** dos quadros no ar.
- **Autenticidade da rede:** o cliente está falando com o AP legítimo.

Essa proteção vale apenas **entre o dispositivo e o AP**. Depois do AP, os dados seguem pela rede cabeada sem essa camada; por isso cifragem fim a fim (HTTPS, SSH, VPN) continua necessária.

## Histórico

| Geração         | Situação                                                             |
| --------------- | -------------------------------------------------------------------- |
| WEP             | Quebrado: a chave pode ser recuperada em minutos. Não deve ser usado |
| WPA (TKIP)      | Solução de transição, também obsoleta                                |
| WPA2 (AES-CCMP) | Amplamente usado; seguro com senha forte e atualizações              |
| WPA3            | Atual; corrige fraquezas do WPA2 e exige proteções adicionais        |

## Modos pessoal e corporativo

| Modo                               | Autenticação                                                         | Indicado para                |
| ---------------------------------- | -------------------------------------------------------------------- | ---------------------------- |
| Pessoal (WPA2-PSK, WPA3-SAE)       | Uma senha compartilhada                                              | Casas e pequenos escritórios |
| Corporativo (WPA2/WPA3-Enterprise) | Credenciais individuais via 802.1X/EAP e um servidor de autenticação | Organizações                 |

No modo corporativo, cada usuário tem a própria credencial: revogar o acesso de uma pessoa não exige trocar a senha de todos, e os registros mostram quem se conectou.

## Como as chaves são negociadas

Após a autenticação, cliente e AP executam um **handshake de quatro vias**, que prova que ambos conhecem o segredo e deriva **chaves de sessão** exclusivas para aquele cliente. As chaves de cifragem dos quadros nunca são transmitidas.

### O que o WPA3 melhora

- **SAE** substitui a autenticação por senha do WPA2: capturar o handshake não permite testar senhas offline, e o sigilo futuro protege sessões passadas mesmo se a senha vazar depois.
- **Proteção de quadros de gerência** (PMF) obrigatória, dificultando desconexões forçadas.
- **Enhanced Open (OWE)** cifra redes abertas sem senha, protegendo contra escuta passiva — mas sem autenticar o AP.

## Riscos comuns

- **Senha fraca no WPA2-PSK:** o handshake capturado pode ser atacado por dicionário offline.
- **WPS:** o método de conexão por PIN tem fraquezas conhecidas; desative-o.
- **Redes abertas públicas:** qualquer pessoa pode ouvir o tráfego não cifrado nas camadas de cima e criar um **AP falso** (evil twin) com o mesmo nome.
- **Firmware desatualizado** do roteador.
- **Senha padrão de administração** do roteador.

## Boas práticas para redes domésticas

1. Use WPA3 ou, na falta, WPA2 com AES; nunca WEP ou TKIP.
2. Senha longa e única para o Wi-Fi; outra, diferente, para administrar o roteador.
3. Desative WPS e administração remota.
4. Mantenha o firmware atualizado.
5. Crie uma **rede de convidados** isolada para visitas e dispositivos IoT.
6. Revise periodicamente quais dispositivos estão conectados.

::: lab vlan

## Aplicação no NetAtlas

O NetAtlas não audita redes sem fio. A ferramenta **Segurança** verifica certificados TLS de serviços autorizados — a proteção que continua valendo depois que o tráfego sai do Wi-Fi.

## Perguntas de revisão

Q: Por que a cifragem do Wi-Fi não substitui o HTTPS?
A: Porque protege apenas o trecho entre o dispositivo e o ponto de acesso; depois dele os dados seguem sem essa proteção.

Q: Que vantagem o SAE do WPA3 traz sobre o PSK do WPA2?
A: Impede ataques de dicionário offline a partir do handshake capturado e oferece sigilo futuro.

Q: Por que usar uma rede de convidados?
A: Para isolar visitantes e dispositivos menos confiáveis da rede principal.
