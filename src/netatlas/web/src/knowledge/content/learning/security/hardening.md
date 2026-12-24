---
title: Hardening de serviços e equipamentos de rede
summary: Como reduzir a exposição de servidores, roteadores e aplicações — inventário, desativar o desnecessário, atualização, credenciais, configuração segura, menor privilégio, registros e cópias de segurança.
order: 10
level: Intermediário
keywords:
  [
    hardening,
    endurecimento,
    configuração segura,
    secure configuration,
    atualização,
    patch,
    senha padrão,
    default password,
    menor privilégio,
    least privilege,
    serviço desnecessário,
    porta aberta,
    administração remota,
    backup,
    cópia de segurança,
    inventário,
    linha de base,
  ]
protocols: [ssh, tls, snmp, http, ntp]
labs: [firewall]
tools: [security, services, devices, settings]
refs: [nist-800-41, cartilha-certbr, rfc8996, rfc3414]
---

## Definição

**Hardening** (endurecimento) é o processo de configurar sistemas para reduzir sua superfície de ataque e o impacto de falhas: remover o que não é necessário, proteger o que precisa existir e registrar o que acontece. Vale para servidores, estações, roteadores, switches, pontos de acesso e aplicações.

## Ponto de partida: inventário

Não se protege o que não se conhece. Mantenha uma lista de:

- equipamentos e sistemas, com versão de software e responsável;
- serviços expostos em cada um (endereço, porta, protocolo);
- contas, especialmente as administrativas;
- dependências (quem precisa falar com quem).

## Lista de verificação

| Área                | Prática                                                                                            |
| ------------------- | -------------------------------------------------------------------------------------------------- |
| Serviços            | Desativar o que não é usado; expor cada serviço só às redes que precisam dele                      |
| Atualização         | Aplicar correções de segurança com prioridade, sobretudo em sistemas expostos à Internet           |
| Credenciais         | Trocar senhas padrão; senhas únicas e fortes; múltiplos fatores para acesso administrativo         |
| Protocolos          | Substituir versões inseguras (Telnet → SSH, HTTP → HTTPS, SNMPv2c → SNMPv3, TLS 1.0/1.1 → 1.2/1.3) |
| Administração       | Interfaces de gerência acessíveis só de uma rede de gerência ou VPN, nunca da Internet             |
| Privilégios         | Serviços rodando com contas sem privilégio; usuários com o mínimo necessário                       |
| Registro            | Logs habilitados, com relógio sincronizado (NTP), enviados a um local protegido                    |
| Cópias de segurança | Backups regulares das configurações e dos dados, testados periodicamente                           |
| Firewall            | Política de negação por padrão, também no host                                                     |
| Documentação        | Registrar o que foi alterado e por quê                                                             |

## Equipamentos de rede

- Desativar serviços de administração inseguros e restringir os seguros por origem.
- Desativar recursos que permitem a qualquer software interno abrir portas automaticamente no roteador, se não forem necessários.
- Desativar portas de switch não usadas.
- Proteger o plano de controle: autenticação em protocolos de roteamento, proteção de BPDU e DHCP snooping.
- Guardar e versionar as configurações.

## Aplicações web

- Executar com usuário sem privilégios, nunca como administrador do sistema.
- Validar todas as entradas.
- Não expor mensagens de erro detalhadas.
- Usar HTTPS com HSTS e cookies com atributos de segurança.
- Não guardar credenciais no código nem em repositórios.

## Verificar, não presumir

Após aplicar medidas, verifique: quais portas realmente respondem, se o certificado está correto, se a versão antiga do protocolo foi mesmo desativada. Repita após mudanças. Lembre que uma porta aberta é um fato a explicar, não prova de vulnerabilidade; e que uma porta que não responde pode estar filtrada, não necessariamente fechada.

::: lab firewall

## O próprio NetAtlas como exemplo

O NetAtlas aplica vários desses princípios: exige um token de acesso, limita os diagnósticos ao escopo de redes e portas autorizado pelo operador, aplica limites de frequência e tempo, não inicia operações sem ação explícita do usuário e o servidor se recusa a executar como administrador do sistema (root). A página **Configurações** mostra o escopo e os limites em vigor.

## Aplicação no NetAtlas

- **Serviços e protocolos** confirma quais portas TCP aceitam conexão em destinos autorizados.
- **Segurança** verifica certificados TLS e mostra as hipóteses e limitações do motor.
- **Dispositivos** ajuda a manter o inventário de vizinhos observados.

## Perguntas de revisão

Q: Por que o inventário é o primeiro passo do hardening?
A: Porque só é possível proteger e atualizar os sistemas e serviços que se sabe que existem.

Q: Onde devem ficar acessíveis as interfaces de administração de equipamentos?
A: Apenas numa rede de gerência ou por VPN, nunca diretamente pela Internet.

Q: Por que aplicações web não devem rodar como administrador do sistema?
A: Para que uma falha na aplicação não dê ao atacante controle total da máquina.
