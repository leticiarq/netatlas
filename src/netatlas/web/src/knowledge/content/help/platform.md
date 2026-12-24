---
title: Visão geral da plataforma
summary: O que o NetAtlas faz, como as áreas se conectam e quais limites de segurança valem para toda a ferramenta.
order: 1
keywords:
  [
    netatlas,
    visão geral,
    começar,
    introdução,
    token,
    escopo,
    autorização,
    consentimento,
  ]
articles: [fundamentals/o-que-e-uma-rede, architecture/modelo-tcp-ip]
labs: [osi]
tools: [dashboard, settings]
---

## O que é o NetAtlas

O NetAtlas reúne duas partes. As **ferramentas operacionais** (Painel, Dispositivos, Sub-redes, Rotas, Conectividade, Latência e perda, Serviços e protocolos, Análise de pacotes, Monitoramento, Segurança, Histórico, Alertas e Configurações) consultam o servidor onde a API está em execução. A área de **Conhecimento** (Aprender, Protocolos, Laboratórios, Glossário e Referências) explica os conceitos de redes de computadores, com simulações que rodam apenas no navegador.

## Como acessar

1. O operador inicia a API no servidor com um token de acesso definido na variável `NETATLAS_TOKEN`.
2. Abra o endereço da interface informado pelo operador e cole o token em **Token de acesso da API**.
3. O token fica somente na memória da aba: ao recarregar ou fechar a página, informe-o de novo.

## Escopo autorizado

Toda sonda ativa — ping, traceroute, testes de porta, HTTP e TLS — só é aceita para destinos dentro das redes e portas que o operador autorizou no servidor. A página [Configurações](#settings) mostra esse escopo; a interface não consegue ampliá-lo. Cada diagnóstico exige marcar **Confirmo autorização para este destino, porta e tráfego.** antes de ser executado: nada é iniciado automaticamente.

## Dados reais e simulações

- Resultados das ferramentas vêm do servidor e ficam registrados no [Histórico](#history).
- Laboratórios simulados mostram cenários didáticos com dados fictícios e endereços de documentação, sempre identificados como simulação.
- Experimentos reais, dentro dos laboratórios, usam os mesmos formulários, limites e verificações das ferramentas.

## Como as áreas se conectam

Cada ferramenta tem um painel **Aprenda mais** com links para artigos, protocolos e laboratórios relacionados. Cada artigo indica as ferramentas onde o conceito pode ser observado. Os resultados dos diagnósticos trazem uma interpretação com hipóteses e limitações, sem afirmar mais do que a evidência permite.

## Limites importantes

- Ausência de resposta a ICMP não prova que um equipamento está desligado: filtros podem descartar as mensagens.
- Uma porta acessível não significa que o serviço esteja vulnerável.
- O NetAtlas não executa varreduras, não altera firewalls nem configurações de rede e não roda como administrador do sistema (root).
