---
title: Serviços e protocolos
summary: Testes DNS, TCP, HTTP, HTTPS e TLS em portas autorizadas, com interpretação de cada resultado.
order: 16
tool: services
keywords:
  [serviços, porta, tcp, dns, http, https, tls, status, handshake, registro]
articles:
  [
    transport/conexao-tcp,
    application/dns,
    application/http,
    application/https,
    security/tls,
  ]
labs: [dns, http, tls, real-tcp, real-dns, real-http, real-tls]
tools: [diagnostics, security]
---

## Para que serve

Verifica se um serviço específico responde no destino e na porta informados, de acordo com o protocolo escolhido.

## Passo a passo

1. Escolha o tipo: DNS, TCP, HTTP, HTTPS ou TLS.
2. Informe o IP de destino e a **Porta autorizada**. Os valores iniciais seguem as portas convencionais: 53 para DNS, 80 para HTTP e TCP, 443 para HTTPS e TLS.
3. Para DNS, informe o domínio e marque os tipos de registro desejados.
4. Marque a confirmação de autorização e clique em **Executar diagnóstico**.

## Como interpretar

- **TCP**: handshake concluído indica que algum processo aceitou a conexão naquela porta; recusa indica que o host respondeu sem serviço; ausência de resposta costuma indicar filtro.
- **DNS**: NXDOMAIN significa que o nome não existe; NOERROR sem registros significa que o nome existe sem aquele tipo.
- **HTTP / HTTPS**: o código de status vem de uma requisição GET HTTP/1.1. Um 404 ou 500 prova que o servidor web respondeu.
- **HTTPS**: antes da requisição, o certificado é validado para o IP informado. Certificados emitidos apenas para nomes DNS falham nessa etapa e a requisição HTTP não é feita — um resultado correto, não um defeito do site.
- **TLS**: mostra versão negociada e dias até a expiração do certificado.

## Limitações

Uma porta aberta não indica vulnerabilidade, e o serviço que responde pode não ser o que a porta convencional sugere. Portas são convenções, não regras.
