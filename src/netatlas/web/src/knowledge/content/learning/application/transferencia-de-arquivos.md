---
title: Transferência de arquivos — FTP, FTPS e SFTP
summary: Como o FTP separa controle e dados, por que ele complica firewalls e NAT, e as alternativas seguras FTPS e SFTP.
order: 9
level: Intermediário
keywords:
  [
    ftp,
    sftp,
    ftps,
    file transfer,
    transferência de arquivos,
    modo ativo,
    modo passivo,
    pasv,
    porta 21,
    porta 20,
    ssh,
    scp,
  ]
protocols: [ftp, sftp, ssh, tls, tcp]
labs: [firewall, nat]
tools: [services, security]
refs: [rfc959, rfc4217, sftp-draft, rfc4251, kurose]
---

## FTP

O **FTP** (File Transfer Protocol), especificado na RFC 959, é um dos protocolos de aplicação mais antigos ainda em uso. Ele permite listar diretórios, enviar e baixar arquivos num servidor remoto.

Sua característica marcante é usar **duas conexões TCP**:

- **Conexão de controle** (porta 21 do servidor): comandos como `USER`, `PASS`, `LIST`, `RETR` e respostas numeradas. Fica aberta durante toda a sessão.
- **Conexão de dados**: aberta a cada transferência de arquivo ou listagem e fechada ao final.

Por isso se diz que o FTP envia o controle **fora da banda** — diferentemente do HTTP, em que comandos e dados viajam na mesma conexão.

## Modo ativo e modo passivo

| Modo           | Quem abre a conexão de dados                                        | Efeito                                                                                 |
| -------------- | ------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| Ativo          | O servidor conecta-se a uma porta do cliente (a partir da porta 20) | Bloqueado por firewalls e NAT do lado do cliente                                       |
| Passivo (PASV) | O cliente conecta-se a uma porta alta informada pelo servidor       | Funciona melhor com NAT no cliente, mas o servidor precisa liberar uma faixa de portas |

Como os endereços e portas viajam **dentro** da conversa de controle, firewalls e NAT precisam de módulos auxiliares que leiam o FTP para abrir as portas certas — mais um motivo pelo qual o FTP é difícil de operar com segurança.

## O problema de segurança

O FTP tradicional transmite **usuário, senha e arquivos em texto claro**. Quem captura o tráfego lê tudo. Existem duas alternativas seguras, com nomes parecidos e funcionamento diferente:

| Protocolo | O que é                                                   | Transporte           | Porta convencional                    |
| --------- | --------------------------------------------------------- | -------------------- | ------------------------------------- |
| FTPS      | FTP protegido por TLS (RFC 4217)                          | TCP, duas conexões   | 21 (TLS explícito) ou 990 (implícito) |
| SFTP      | Subsistema de transferência de arquivos do SSH; não é FTP | TCP, uma conexão SSH | 22                                    |

O **SFTP** é um protocolo próprio que roda dentro de uma sessão SSH: autenticação, cifragem e integridade vêm do SSH, e há uma única conexão. Isso o torna mais simples de liberar em firewalls.

## Exemplo de diálogo FTP

```text
S: 220 servidor pronto
C: USER ana
S: 331 senha necessária
C: PASS (em texto claro)
S: 230 login efetuado
C: PASV
S: 227 Entering Passive Mode (192,0,2,20,195,80)
C: RETR relatorio.pdf
S: 150 abrindo conexão de dados
S: 226 transferência concluída
```

Na resposta ao `PASV`, os quatro primeiros números são o IP (192.0.2.20) e os dois últimos formam a porta: 195 × 256 + 80 = 50000.

## Quando usar o quê

- Prefira **SFTP** ou HTTPS para transferências novas.
- Use **FTPS** quando um parceiro só aceita FTP, mas exige cifragem.
- Evite FTP sem TLS fora de redes isoladas e de laboratório.

## Relação com cibersegurança

Servidores FTP com acesso anônimo habilitado por engano expõem arquivos. A presença de FTP sem TLS na rede é um achado de auditoria comum — mas a porta 21 aberta, sozinha, não prova vulnerabilidade: é preciso verificar se o serviço aceita TLS e como a autenticação está configurada.

## Aplicação no NetAtlas

A verificação de porta TCP de **Serviços e protocolos** mostra se as portas 21 ou 22 aceitam conexão num destino autorizado. **Segurança** reúne verificações de exposição.

## Perguntas de revisão

Q: Quantas conexões TCP o FTP usa e para quê?
A: Duas: uma de controle, para comandos, e uma de dados, aberta a cada transferência.

Q: SFTP é FTP sobre TLS?
A: Não. SFTP é um protocolo de transferência que roda dentro do SSH; FTP sobre TLS é FTPS.

Q: Por que o modo passivo funciona melhor quando o cliente está atrás de NAT?
A: Porque é o cliente que abre a conexão de dados para fora, o que o NAT permite naturalmente.
