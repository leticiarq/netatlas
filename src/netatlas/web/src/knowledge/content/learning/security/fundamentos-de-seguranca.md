---
title: Fundamentos de segurança de redes — CIA, autenticação, controle de acesso e superfície de ataque
summary: Confidencialidade, integridade e disponibilidade, autenticação e autorização, superfície de ataque, defesa em profundidade e por que exposição não é o mesmo que vulnerabilidade.
order: 1
level: Iniciante
keywords:
  [
    segurança,
    security,
    cia,
    confidencialidade,
    integridade,
    disponibilidade,
    autenticação,
    authentication,
    autorização,
    authorization,
    controle de acesso,
    access control,
    superfície de ataque,
    attack surface,
    defesa em profundidade,
    menor privilégio,
    ameaça,
    vulnerabilidade,
    risco,
  ]
protocols: [tls, ssh, https]
labs: [firewall, tls]
tools: [security, services]
refs: [cartilha-certbr, nist-800-41, nist-800-94, kurose]
---

## Os três objetivos

A segurança da informação costuma ser resumida em três propriedades, a tríade **CIA**:

| Propriedade           | Significado                          | Ameaça típica              | Controle típico                           |
| --------------------- | ------------------------------------ | -------------------------- | ----------------------------------------- |
| **Confidencialidade** | Só quem deve pode ler                | Escuta do tráfego          | Criptografia, controle de acesso          |
| **Integridade**       | Dados não são alterados sem detecção | Modificação no caminho     | Hashes, assinaturas, cifragem autenticada |
| **Disponibilidade**   | O serviço funciona quando necessário | Negação de serviço, falhas | Redundância, capacidade, filtragem        |

Outras propriedades complementam a tríade: **autenticidade** (a origem é quem diz ser) e **não repúdio** (o autor não pode negar uma ação).

## Ameaça, vulnerabilidade e risco

| Termo           | Significado                                                        | Exemplo                               |
| --------------- | ------------------------------------------------------------------ | ------------------------------------- |
| Ativo           | O que tem valor                                                    | Banco de dados de clientes            |
| Ameaça          | O que pode causar dano                                             | Atacante buscando credenciais         |
| Vulnerabilidade | Fraqueza explorável                                                | Software sem atualização de segurança |
| Risco           | Probabilidade × impacto de uma ameaça explorar uma vulnerabilidade | Vazamento dos dados                   |

Um ponto essencial: **exposição não é vulnerabilidade**. Uma porta acessível revela que há um serviço respondendo; se ele é vulnerável depende da versão, da configuração e da autenticação. Da mesma forma, um host que não responde a ping não está necessariamente desligado.

## Autenticação, autorização e auditoria

- **Autenticação:** provar quem você é — algo que você sabe (senha), tem (token, chave) ou é (biometria). Combinar fatores (MFA) reduz muito o risco de senhas vazadas.
- **Autorização:** decidir o que quem foi autenticado pode fazer.
- **Auditoria (registro):** guardar quem fez o quê e quando, para investigação.

### Controle de acesso

Modelos comuns:

- **Por papéis (RBAC):** permissões associadas a funções (operador, administrador).
- **Princípio do menor privilégio:** cada usuário, processo ou serviço recebe apenas o mínimo necessário.
- **Negação por padrão:** tudo que não é explicitamente permitido é proibido.

## Superfície de ataque

É o conjunto de pontos pelos quais um atacante pode interagir com um sistema: serviços expostos, interfaces de administração, contas, dispositivos, pessoas. Reduzir a superfície — desligar o que não é usado, fechar portas desnecessárias, remover contas antigas — é uma das medidas mais eficazes.

## Defesa em profundidade

Nenhum controle é perfeito. Camadas independentes fazem com que a falha de uma não comprometa tudo:

1. Segmentação da rede e firewalls.
2. Atualização e configuração segura dos sistemas.
3. Autenticação forte e menor privilégio.
4. Criptografia em trânsito e em repouso.
5. Monitoramento e resposta a incidentes.
6. Cópias de segurança testadas.

## Segurança e redes

Muitos protocolos clássicos foram projetados para redes de confiança e não autenticam mensagens (ARP, DHCP, DNS tradicional, SMTP original). As defesas modernas acrescentam autenticação e cifragem (TLS, SSH, DNSSEC, WPA3) ou controles na infraestrutura (inspeção de ARP, DHCP snooping). Ver [Segurança de protocolos](#learning/security/seguranca-de-protocolos).

## Ética e autorização

Testes de segurança — varreduras, diagnósticos, capturas de tráfego — só devem ser feitos em redes próprias ou com **autorização explícita** de quem as administra. Além de questão ética, é exigência legal em muitos países. O NetAtlas reforça isso limitando diagnósticos aos alvos autorizados configurados no servidor e exigindo confirmação a cada execução.

## Aplicação no NetAtlas

**Segurança** verifica certificados TLS de serviços autorizados e lista as hipóteses e limitações do motor. **Serviços e protocolos** mostra quais serviços respondem, com a ressalva de que um serviço acessível não é, por si só, uma vulnerabilidade.

## Perguntas de revisão

Q: Uma inundação de tráfego que derruba um site afeta qual propriedade da tríade?
A: A disponibilidade.

Q: Qual a diferença entre autenticação e autorização?
A: Autenticação verifica quem é o usuário; autorização decide o que ele pode fazer.

Q: Encontrar a porta 22 aberta num servidor significa que ele está vulnerável?
A: Não. Significa que há um serviço exposto; a vulnerabilidade depende do software, da configuração e das credenciais.
