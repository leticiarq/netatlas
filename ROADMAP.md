# Roadmap

O roadmap é incremental: cada milestone deve deixar uma base utilizável e documentar conceitos de redes sem antecipar camadas desnecessárias.

## M00 — Foundation (atual)

- Estrutura do repositório, pacote Python e ambiente editável.
- CLI mínima, testes e checks automatizados de qualidade e segurança.
- Documentação inicial de requisitos, arquitetura e uso autorizado.

## M01 — Núcleo de endereçamento

- Utilitários IPv4/IPv6 para parsing, CIDR, subnetting e VLSM, com testes determinísticos.
- Comandos CLI para apresentar e validar cálculos de endereçamento.

## M02 — Diagnóstico local de conectividade

- Inspeção de interfaces e diagnóstico explícito de conectividade local.
- Definir limites, permissões e comportamento por sistema operacional antes de sondar destinos.

## M03 — DNS e serviços

- Diagnóstico DNS e verificações TCP/UDP e HTTP(S) com timeouts e escopo de destino claro.

## M04 — Inventário e observabilidade

- Persistência local somente quando necessária, histórico de medições e inventário controlado pelo operador.

## M05+ — Expansão guiada por uso

- Avaliar descoberta ARP, PCAP, rotas, SNMP, Wi-Fi, topologia, API, dashboard e agentes remotos em propostas separadas, considerando autorização, plataforma, custo operacional e privacidade.

As milestones futuras são propostas, não funcionalidades já disponíveis nem compromissos de prazo.
