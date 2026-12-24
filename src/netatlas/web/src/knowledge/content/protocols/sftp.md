---
acronym: SFTP
name: SSH File Transfer Protocol
category: application
kind: Subsistema do SSH para acesso a arquivos; não é o FTP sobre SSH nem o FTPS
layer: Aplicação (7), sobre SSH
purpose: Transferir e gerenciar arquivos remotos dentro de um canal SSH cifrado e autenticado.
transport: SSH sobre TCP
ports: Usa a porta do SSH, 22 (TCP), por convenção
related: [ssh, ftp, tcp]
refs: [sftp-draft, rfc4251, rfc4253]
labs: [real-tcp]
tools: [services]
articles: [application/transferencia-de-arquivos, application/acesso-remoto]
keywords: [sftp, ssh, transferência segura, arquivos, porta 22, scp, ftps]
---

## Funcionamento

O cliente estabelece uma sessão SSH normal e abre um canal pedindo o subsistema sftp. A partir daí, troca pacotes binários com identificadores de requisição: abrir arquivo, ler blocos, escrever, listar diretório, obter atributos. Tudo usa uma única conexão TCP, sem conexões de dados separadas como no FTP. O protocolo nunca foi publicado como RFC; a referência mais usada é o rascunho da IETF da versão 3, implementado pelo OpenSSH.

## Tipos de mensagens

| Mensagem               | Função                          |
| ---------------------- | ------------------------------- |
| INIT / VERSION         | Negociar versão                 |
| OPEN / CLOSE           | Abrir e fechar arquivo (handle) |
| READ / WRITE           | Ler e escrever blocos           |
| OPENDIR / READDIR      | Listar diretório                |
| STAT                   | Obter atributos                 |
| STATUS / DATA / HANDLE | Respostas                       |

## Exemplo de comunicação

```text
cliente -> 192.0.2.20:22   sessão SSH autenticada
cliente                    CHANNEL_OPEN session + subsystem "sftp"
cliente -> servidor        INIT v3
servidor -> cliente        VERSION 3
cliente -> servidor        OPEN "relatorio.txt" (leitura)
servidor -> cliente        HANDLE h1
cliente -> servidor        READ h1 offset 0 len 32768
servidor -> cliente        DATA ...
```

## Características de segurança

Herda a proteção do SSH: confidencialidade, integridade e autenticação. Os mesmos cuidados se aplicam: verificar a chave do servidor, preferir chaves a senhas e restringir contas de transferência ao diretório necessário.
