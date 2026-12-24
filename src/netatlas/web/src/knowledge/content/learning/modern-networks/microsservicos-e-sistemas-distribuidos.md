---
title: Microsserviços e sistemas distribuídos — comunicação entre serviços
summary: Como serviços conversam pela rede — chamadas síncronas e mensagens assíncronas, descoberta de serviços, tempos limite, novas tentativas, falhas parciais, observabilidade e segurança entre serviços.
order: 5
level: Avançado
keywords:
  [
    microsserviços,
    microservices,
    sistemas distribuídos,
    distributed systems,
    api,
    rest,
    grpc,
    fila,
    mensageria,
    message queue,
    descoberta de serviços,
    service discovery,
    timeout,
    retry,
    nova tentativa,
    backoff,
    circuit breaker,
    idempotência,
    observabilidade,
    tracing,
    service mesh,
    mtls,
  ]
protocols: [http, tcp, tls, dns, quic]
labs: [http, tcp-udp]
tools: [services, history]
refs: [rfc9110, rfc9113, kurose, k8s-networking]
---

## Da aplicação única aos serviços

Num sistema **monolítico**, as partes se comunicam por chamadas de função na mesma memória: rápidas e confiáveis. Em **microsserviços**, cada parte é um serviço independente, e as chamadas atravessam a rede. Ganha-se independência de implantação e escala por componente; perde-se a simplicidade — a rede passa a fazer parte de cada operação.

## As falácias da computação distribuída

Uma lista clássica, atribuída a L. Peter Deutsch e colegas da Sun Microsystems nos anos 1990, resume suposições que parecem óbvias e são falsas numa rede:

1. A rede é confiável.
2. A latência é zero.
3. A largura de banda é infinita.
4. A rede é segura.
5. A topologia não muda.
6. Há um único administrador.
7. O custo de transporte é zero.
8. A rede é homogênea.

Cada uma corresponde a um assunto desta área: perdas e retransmissões, atrasos, gargalos, ataques, roteamento, sistemas autônomos, overhead, interoperabilidade.

## Estilos de comunicação

| Estilo                         | Como funciona                                                         | Exemplos                       | Característica                                                     |
| ------------------------------ | --------------------------------------------------------------------- | ------------------------------ | ------------------------------------------------------------------ |
| Síncrono (requisição-resposta) | O chamador espera a resposta                                          | APIs HTTP, gRPC sobre HTTP/2   | Simples; o chamador fica preso se o outro estiver lento            |
| Assíncrono (mensagens)         | O produtor publica numa fila ou tópico; consumidores processam depois | Filas e sistemas de mensageria | Desacopla serviços; complica o raciocínio sobre ordem e duplicação |

## Descoberta de serviços

Instâncias aparecem e desaparecem. Os serviços se encontram por **nomes** resolvidos por DNS interno ou por um registro de serviços, frequentemente com um balanceador na frente. Ver [Redes em contêineres](#learning/modern-networks/redes-em-containers).

## Lidando com falhas parciais

Num sistema distribuído, alguma parte está sempre falhando. Padrões essenciais:

| Padrão                      | Ideia                                                                                                                         |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| Tempo limite (timeout)      | Nunca esperar para sempre; definir quanto uma chamada pode demorar                                                            |
| Novas tentativas com recuo  | Repetir após falhas temporárias, esperando intervalos crescentes e aleatórios — como o recuo exponencial do TCP e do Ethernet |
| Idempotência                | Garantir que repetir uma operação não cause efeitos duplicados                                                                |
| Disjuntor (circuit breaker) | Parar de chamar um serviço que está falhando, dando tempo para ele se recuperar                                               |
| Degradação graciosa         | Oferecer uma resposta parcial em vez de falhar por inteiro                                                                    |

Novas tentativas sem recuo podem transformar uma lentidão em colapso: todos os clientes repetem ao mesmo tempo e multiplicam a carga.

### Orçamento de latência

Se uma página chama três serviços em sequência, cada um com 50 ms, a página leva pelo menos 150 ms, mais o RTT entre eles. Chamadas em paralelo reduzem o total ao da mais lenta. A latência de **cauda** (as requisições mais lentas, como o percentil 99) importa: com muitas chamadas por página, é provável que pelo menos uma seja lenta.

## Observabilidade

Para entender um sistema distribuído é preciso:

- **Registros** com identificadores de requisição propagados entre serviços;
- **Métricas** de latência, taxa de erros e volume;
- **Rastreamento distribuído**, que mostra o caminho de uma requisição por todos os serviços.

Relógios sincronizados (NTP) são indispensáveis para correlacionar eventos.

## Segurança entre serviços

A rede interna não deve ser considerada confiável. Práticas comuns:

- **TLS mútuo (mTLS):** cada serviço apresenta certificado, autenticando os dois lados.
- **Autorização por serviço:** cada serviço só pode chamar o que precisa.
- **Políticas de rede** e segmentação limitando quem fala com quem.

Uma **malha de serviços** (service mesh) implementa mTLS, novas tentativas e métricas em proxies ao lado de cada serviço, sem alterar o código.

## Aplicação no NetAtlas

O NetAtlas é um exemplo pequeno: a interface web chama a API do servidor, que executa diagnósticos com tempos limite e limites de frequência. **Serviços e protocolos** permite testar, com autorização, as dependências de uma aplicação — DNS, conexão TCP, TLS e HTTP — e o **Histórico** guarda os resultados para comparação.

## Perguntas de revisão

Q: Por que toda chamada entre serviços precisa de tempo limite?
A: Porque a rede ou o serviço chamado podem não responder; sem limite, o chamador fica preso e acumula recursos.

Q: Por que novas tentativas exigem operações idempotentes?
A: Porque a primeira tentativa pode ter sido executada mesmo sem resposta; repetir não deve causar efeito duplicado.

Q: O que é latência de cauda?
A: O tempo das requisições mais lentas, como o percentil 99, que afeta páginas que dependem de muitas chamadas.
