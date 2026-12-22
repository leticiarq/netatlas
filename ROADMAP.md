# Roadmap

O roadmap é incremental: cada milestone deve deixar uma base utilizável e documentar conceitos de redes sem antecipar camadas desnecessárias.

## M00 — Foundation (concluída)

- Estrutura do repositório, pacote Python e ambiente editável.
- CLI mínima, testes e checks automatizados de qualidade e segurança.
- Documentação inicial de requisitos, arquitetura e uso autorizado.

## M01 — Network Diagnostics (implementada)

- Inspeção de interfaces, gateway, ICMP, taxa observada e throughput TCP opcional.
- Limites, permissões e comportamento Linux documentados em `docs/network-diagnostics.md`.

## M02 — Network Discovery (implementada)

- Consulta passiva da tabela de vizinhos, ARP e NDP em pequenos trechos locais autorizados.
- Inventário local de IP/MAC, primeira e última observação, novos dispositivos e mudanças de associação.
- Fabricante estimado por CSV OUI local e exportação JSON; limites e tráfego em `docs/discovery.md`.

## M03 — IP Addressing & Routing (implementada)

- Validação IPv4/IPv6, conversão binária, sub-redes, CIDR, VLSM e sobreposições.
- Tabelas de roteamento e consulta da rota do kernel; traceroute UDP com autorização e limites.
- Fundamentos e laboratórios offline de Dijkstra e Bellman-Ford em `docs/addressing-routing.md` e `labs/`.

## M04 — DNS e serviços

- Diagnóstico DNS e verificações TCP/UDP e HTTP(S) com timeouts e escopo de destino claro.

## M05 — Observabilidade

- Histórico de medições, evolução do inventário e observabilidade controlada pelo operador.

## M06+ — Expansão guiada por uso

- Avaliar PCAP, rotas, SNMP, Wi-Fi, topologia, API, dashboard e agentes remotos em propostas separadas, considerando autorização, plataforma, custo operacional e privacidade.

As milestones futuras são propostas, não funcionalidades já disponíveis nem compromissos de prazo.
