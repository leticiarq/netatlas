---
title: Acesso remoto — SSH e Telnet
summary: Por que o Telnet foi abandonado, como o SSH protege sessões remotas, autenticação por chave pública e túneis.
order: 10
level: Intermediário
keywords:
  [
    ssh,
    secure shell,
    telnet,
    acesso remoto,
    remote access,
    terminal,
    chave pública,
    public key,
    host key,
    fingerprint,
    túnel,
    port forwarding,
    porta 22,
    porta 23,
  ]
protocols: [ssh, sftp, tcp]
labs: [firewall]
tools: [services, security]
refs: [rfc4251, rfc4253, kurose, cartilha-certbr, nist-800-41]
---

## O problema

Administrar servidores e equipamentos de rede exige um terminal remoto: digitar comandos numa máquina distante como se estivesse diante dela. O desafio é fazer isso sem que credenciais e comandos fiquem expostos no caminho.

## Telnet

O **Telnet** foi o protocolo clássico de terminal remoto, sobre TCP na porta 23. Ele transmite tudo — inclusive usuário e senha — **em texto claro**. Qualquer pessoa com acesso ao caminho (outro host num Wi-Fi aberto, um equipamento comprometido) pode capturar a sessão inteira.

Hoje o Telnet só se justifica em laboratórios isolados ou em equipamentos legados sem alternativa, e mesmo assim em redes de gerência separadas.

## SSH

O **SSH** (Secure Shell) substitui o Telnet com segurança. Roda sobre TCP, por convenção na porta 22, e é dividido em três protocolos:

| Componente              | Função                                                                                               |
| ----------------------- | ---------------------------------------------------------------------------------------------------- |
| Transporte (RFC 4253)   | Troca de chaves, cifragem, integridade e autenticação do **servidor**                                |
| Autenticação de usuário | Senha, chave pública ou outros métodos                                                               |
| Conexão                 | Multiplexa canais: terminal, execução de comandos, encaminhamento de portas, subsistemas como o SFTP |

## Autenticando o servidor

Na primeira conexão, o cliente recebe a **chave de host** do servidor e mostra sua impressão digital (fingerprint). Se o usuário a aceita, ela é guardada; em conexões futuras, uma chave diferente gera um alerta. Esse modelo é chamado de **confiança no primeiro uso**. Um alerta de chave alterada pode significar reinstalação legítima — ou um ataque de interceptação. Confirme por outro canal antes de aceitar.

## Autenticando o usuário

- **Senha:** simples, mas sujeita a tentativas automatizadas de adivinhação.
- **Chave pública:** o usuário gera um par de chaves; a pública fica no servidor, a privada só com o usuário (de preferência protegida por senha). O servidor desafia o cliente a provar que tem a chave privada, sem que ela trafegue.

A autenticação por chave, com senha desativada, elimina ataques de força bruta contra senhas.

## Encaminhamento de portas

O SSH pode criar túneis cifrados para outros serviços:

```text
ssh -L 8080:servidor-interno:80 usuario@bastiao.example.com
```

Conexões feitas a `localhost:8080` no cliente atravessam o SSH até o bastião, que as repassa a `servidor-interno:80`. Útil para administração, mas também pode contornar políticas de firewall — por isso muitas organizações restringem esse recurso.

## Comparação

| Critério                       | Telnet | SSH                    |
| ------------------------------ | ------ | ---------------------- |
| Cifragem                       | Não    | Sim                    |
| Autenticação do servidor       | Não    | Sim, por chave de host |
| Autenticação por chave pública | Não    | Sim                    |
| Transferência de arquivos      | Não    | SFTP e SCP             |
| Porta convencional             | 23     | 22                     |

## Relação com cibersegurança

- Servidores SSH expostos à Internet recebem tentativas automatizadas de login constantemente. Mitigações: chave pública, desativar login direto de administrador, limitar origens, limitar tentativas.
- Chaves privadas sem senha copiadas entre máquinas são um risco frequente.
- Porta 22 acessível não é, sozinha, vulnerabilidade: o risco depende da versão, da configuração e das credenciais.

## Aplicação no NetAtlas

A verificação de porta TCP de **Serviços e protocolos** indica se 22 ou 23 aceitam conexão num destino autorizado. Encontrar a porta 23 aberta merece investigação: indica um serviço de terminal sem cifragem.

## Perguntas de revisão

Q: Por que o Telnet é considerado inseguro?
A: Porque transmite credenciais e todo o conteúdo da sessão em texto claro.

Q: O que significa um alerta de chave de host alterada?
A: Que o servidor apresentou uma chave diferente da registrada; pode ser reinstalação legítima ou interceptação, e deve ser confirmado.

Q: Na autenticação por chave pública, a chave privada é enviada ao servidor?
A: Não. O cliente apenas prova que a possui, respondendo a um desafio.
