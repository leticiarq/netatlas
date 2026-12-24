---
acronym: FTP
name: File Transfer Protocol
category: application
kind: Protocolo da camada de aplicação para transferência de arquivos, com conexões de controle e de dados separadas
layer: Aplicação (7)
purpose: Transferir arquivos e listar diretórios entre cliente e servidor.
transport: TCP
ports: 21 para a conexão de controle, por convenção; dados na porta 20 (modo ativo) ou em porta alta negociada (modo passivo)
related: [tcp, sftp, ssh, tls]
refs: [rfc959, rfc4217]
labs: [real-tcp]
tools: [services, packets]
articles:
  [
    application/transferencia-de-arquivos,
    network/nat-pat,
    security/seguranca-de-protocolos,
  ]
keywords:
  [
    ftp,
    transferência de arquivos,
    modo passivo,
    modo ativo,
    pasv,
    porta 21,
    porta 20,
    ftps,
  ]
---

## Funcionamento

O cliente abre uma conexão de controle e envia comandos de texto; o servidor responde com códigos de três dígitos. Cada transferência abre uma conexão de dados separada. No modo ativo, o servidor conecta-se ao cliente; no modo passivo, o servidor informa uma porta e o cliente se conecta a ela, o que funciona melhor atrás de NAT e firewalls.

## Comandos e respostas

| Comando     | Função                  |
| ----------- | ----------------------- |
| USER / PASS | Autenticação            |
| PASV / EPSV | Pedir modo passivo      |
| LIST        | Listar diretório        |
| RETR / STOR | Baixar / enviar arquivo |
| QUIT        | Encerrar                |

Respostas: 1xx preliminar, 2xx sucesso, 3xx aguardando mais informação, 4xx falha temporária, 5xx falha permanente.

## Exemplo de comunicação

```text
servidor  220 Servidor FTP pronto
cliente   USER aluno
servidor  331 Senha necessária
cliente   PASS ********
servidor  230 Login efetuado
cliente   EPSV
servidor  229 Entering Extended Passive Mode (|||50020|)
cliente   RETR relatorio.txt   (dados pela porta 50020)
servidor  226 Transferência concluída
```

## Características de segurança

O FTP tradicional envia usuário, senha e dados em claro. Prefira SFTP (sobre SSH) ou FTPS (FTP com TLS). As conexões de dados dinâmicas complicam regras de firewall e NAT.
