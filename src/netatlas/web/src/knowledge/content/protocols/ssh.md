---
acronym: SSH
name: Secure Shell
category: application
kind: Protocolo da camada de aplicação para acesso remoto seguro
layer: Aplicação (7)
purpose: Oferecer login remoto, execução de comandos, transferência de arquivos e encaminhamento de portas por um canal cifrado e autenticado.
transport: TCP
ports: 22 (TCP), por convenção
related: [tcp, sftp, ftp, tls]
refs: [rfc4251, rfc4253]
labs: [real-tcp]
tools: [services]
articles:
  [
    application/acesso-remoto,
    application/transferencia-de-arquivos,
    security/criptografia,
    security/hardening,
  ]
keywords:
  [
    ssh,
    shell remoto,
    terminal,
    chave pública,
    known_hosts,
    impressão digital,
    fingerprint,
    porta 22,
    túnel,
    telnet,
  ]
---

## Funcionamento

A arquitetura tem três camadas. A camada de transporte negocia algoritmos, troca chaves e autentica o servidor pela chave de host, que o cliente compara com a impressão digital já conhecida. A camada de autenticação de usuário aceita senha ou, preferencialmente, chave pública. A camada de conexão multiplexa canais: sessão interativa, execução de comando, subsistemas como o SFTP e encaminhamento de portas.

## Etapas e mensagens

| Etapa         | Mensagens                                     |
| ------------- | --------------------------------------------- |
| Identificação | Troca de strings de versão (SSH-2.0-...)      |
| Negociação    | KEXINIT, troca de chaves, NEWKEYS             |
| Autenticação  | USERAUTH_REQUEST, USERAUTH_SUCCESS ou FAILURE |
| Conexão       | CHANNEL_OPEN, CHANNEL_DATA, CHANNEL_CLOSE     |

## Exemplo de comunicação

```text
cliente -> 192.0.2.20:22   handshake TCP
servidor -> cliente        SSH-2.0-servidor
cliente <-> servidor       KEXINIT / troca de chaves / NEWKEYS
cliente -> servidor        USERAUTH_REQUEST (publickey)
servidor -> cliente        USERAUTH_SUCCESS
cliente -> servidor        CHANNEL_OPEN session
```

## Características de segurança

Na primeira conexão o cliente precisa confiar na chave do servidor; aceitar uma chave alterada sem verificar abre espaço para interceptação. Boas práticas: autenticação por chave, desativar login direto do administrador e senhas quando possível, limitar tentativas, restringir as origens permitidas e manter o software atualizado. O SSH substitui o Telnet, que trafega tudo em claro.
