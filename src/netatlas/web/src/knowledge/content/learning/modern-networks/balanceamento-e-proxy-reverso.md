---
title: Balanceamento de carga e proxy reverso
summary: Como distribuir requisições entre vários servidores — balanceadores de camada 4 e de camada 7, algoritmos, verificações de saúde, persistência de sessão, terminação TLS e impacto em diagnósticos.
order: 4
level: Intermediário
keywords:
  [
    balanceamento de carga,
    load balancing,
    balanceador,
    load balancer,
    proxy reverso,
    reverse proxy,
    camada 4,
    camada 7,
    round robin,
    menos conexões,
    least connections,
    hash,
    health check,
    verificação de saúde,
    sticky session,
    persistência,
    terminação tls,
    tls termination,
    alta disponibilidade,
    x-forwarded-for,
  ]
protocols: [http, https, tcp, tls, dns]
labs: [http, tls]
tools: [services, monitoring]
refs: [rfc9110, kurose, mdn-http]
---

## O problema

Um único servidor tem limite de capacidade e é ponto único de falha. Colocar vários servidores idênticos resolve as duas coisas, mas cria outra pergunta: **como os clientes se distribuem entre eles**, usando um único endereço?

## Balanceador de carga

Um **balanceador** recebe as conexões num endereço público e as repassa a um conjunto de servidores de trás (backends), segundo um algoritmo, verificando continuamente quais estão saudáveis.

## Camada 4 e camada 7

|                    | Camada 4                   | Camada 7                                                          |
| ------------------ | -------------------------- | ----------------------------------------------------------------- |
| Decide com base em | IPs e portas (TCP/UDP)     | Conteúdo da aplicação: nome do host, caminho, cabeçalhos, cookies |
| Vê o conteúdo?     | Não                        | Sim (precisa terminar o TLS para ver HTTPS)                       |
| Custo              | Menor                      | Maior                                                             |
| Exemplos de uso    | Qualquer protocolo TCP/UDP | Rotear `/api` para um grupo e `/imagens` para outro               |

Um balanceador de camada 7 é um **proxy reverso**: aceita a conexão do cliente e abre outra até o backend.

## Algoritmos

| Algoritmo                      | Funcionamento                                | Quando usar                                |
| ------------------------------ | -------------------------------------------- | ------------------------------------------ |
| Revezamento (round robin)      | Um de cada vez, em ordem                     | Servidores iguais, requisições semelhantes |
| Ponderado                      | Proporcional a pesos                         | Servidores de capacidades diferentes       |
| Menos conexões                 | Para quem tem menos conexões ativas          | Requisições de duração variável            |
| Hash da origem ou de uma chave | O mesmo cliente vai sempre ao mesmo servidor | Afinidade sem cookies                      |

## Verificações de saúde

O balanceador testa periodicamente cada backend — uma conexão TCP, uma requisição HTTP a uma rota de saúde — e retira de circulação os que falham. Uma boa verificação testa o que importa: um servidor que aceita conexões, mas não consegue acessar o banco de dados, não está saudável.

## Persistência de sessão

Se a aplicação guarda a sessão na memória de um servidor, as requisições do mesmo usuário precisam ir sempre para ele (sessão "grudada", via cookie ou hash). Isso atrapalha a distribuição e a retirada de servidores; a alternativa preferível é guardar o estado em um armazenamento compartilhado, tornando os servidores intercambiáveis.

## Terminação TLS

É comum o proxy reverso **terminar o TLS**: ele tem o certificado do site, decifra a requisição e fala com os backends em HTTP — ou, melhor, com TLS novamente, já que a rede interna também pode ser hostil. Vantagens: certificados centralizados e inspeção de camada 7. Cuidado: o proxy vê todo o conteúdo e precisa ser bem protegido.

## Balanceamento por DNS e anycast

Também é possível distribuir clientes no nível de nomes (o DNS responde com endereços diferentes) ou de roteamento (anycast). Esses métodos atuam em escala geográfica e costumam ser combinados com balanceadores locais.

## Efeitos nos diagnósticos

- O servidor de trás vê o IP do balanceador como origem; o IP do cliente vem em cabeçalhos como `X-Forwarded-For`, em que só se deve confiar se for preenchido pelo próprio proxy.
- **502 Bad Gateway** e **503 Service Unavailable** costumam vir do balanceador, quando nenhum backend saudável responde.
- Requisições seguidas podem cair em servidores diferentes, com comportamentos diferentes se as versões não forem iguais.

## Relação com cibersegurança

O proxy reverso é ponto natural para aplicar limitação de taxa, filtros de aplicação e cabeçalhos de segurança, e para esconder a topologia interna. Também concentra risco: uma falha de configuração afeta todos os backends.

## Aplicação no NetAtlas

O teste HTTP de **Serviços e protocolos** mostra o status e os redirecionamentos devolvidos — muitas vezes gerados pelo balanceador. **Monitoramento** faz verificações periódicas sob demanda, semelhantes às verificações de saúde de um balanceador.

## Perguntas de revisão

Q: Qual a diferença essencial entre balanceamento de camada 4 e de camada 7?
A: O de camada 4 decide por endereços e portas; o de camada 7 entende a aplicação e decide pelo conteúdo, como caminho e nome do host.

Q: Por que guardar a sessão em armazenamento compartilhado é melhor que sessões grudadas?
A: Porque torna os servidores intercambiáveis, facilitando distribuição, escala e retirada de servidores.

Q: Um 503 vindo de um balanceador indica o quê?
A: Que ele não encontrou backend saudável disponível para atender a requisição.
