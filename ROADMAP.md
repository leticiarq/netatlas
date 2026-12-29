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

## M04 — Network Protocols (implementada)

- Diagnóstico TCP, UDP por protocolo, DNS A/AAAA/CNAME/MX/TXT, HTTP e TLS validado.
- Diagnóstico web em etapas DNS/ICMP/TCP/TLS/HTTP, com evidências e hipóteses separadas.
- Limites, autorização, material educacional e experimentos de sockets em `docs/protocols.md` e `labs/`.

## M05 — Packet Analysis (implementada)

- PCAP Ethernet clássico validado, cabeçalhos, filtros, fluxos e estatísticas JSON.
- Captura autorizada restrita a SYN IPv4 sem payload via helper separado.
- Limites e lacunas em `docs/packet-analysis.md`.

## M06 — Network Monitoring & Security (implementada)

- Ciclos seriais autorizados de ICMP/serviços, taxas locais e vizinhos passivos.
- Histórico privado com retenção, confirmação/recuperação de alertas e auditoria TLS.
- Estado Wi-Fi quando disponível, relatórios JSON e laboratório offline.
- Escopo e limitações em `docs/monitoring-security.md`.

## M07 — Backend & Persistence (implementada; etapa 08)

- API REST FastAPI sobre o motor M01–M06, com schemas e OpenAPI.
- SQLite privado para inventário, diagnósticos, métricas, eventos, alertas e configurações.
- Token obrigatório, bind local, escopo por IP/porta, limites, concorrência e timeouts.
- Contratos, implantação e limitações em `docs/backend-api.md`.

## M08 — Frontend & Dashboard (implementada; etapa 09)

- Interface React clara e responsiva, com a identidade visual oficial, para as áreas operacionais.
- Consumo da API existente, com adaptadores para cálculos M03 e consulta segura de limites.
- Sessão em memória, operações explícitas, estados vazios, limites e acessibilidade.
- Build estático servido pela API; testes de navegador via ASGI sem rede.
- Uso, contratos e limitações em `docs/frontend-dashboard.md`.

## Área educacional interativa (implementada)

- Aprender, Protocolos, Laboratórios, Glossário, Referências e Central de ajuda no frontend.
- Conteúdo original em Markdown validado por testes; simulações apenas no navegador.
- Experimentos reais sobre os endpoints e a autorização existentes, sem nova API.
- Detalhes em `docs/educational-area.md`. O assistente de IA não faz parte desta etapa.

## Atlas — assistente de Redes de Computadores (em revisão; branch `feat/atlas-rag-assistant`)

- Base de conhecimento privada e local: importação de PDF pela CLI, OCR local
  (Tesseract), SQLite FTS5, páginas impressas verificadas ou inferidas.
- Atlas Conhecimento, modo padrão: busca textual e semântica (opcional) local,
  respostas estruturadas com conteúdos existentes, referências do livro,
  comparações, diagramas, laboratórios e ferramentas. Sem modelo de linguagem.
- Explicação de diagnósticos por regras, com confirmação dos campos usados;
  "Perguntar ao Atlas" em artigos e protocolos.
- Atlas IA: interface de provedor pronta e desligada. A integração com o Ollama
  local ficou como experimental; nenhum provedor externo foi integrado.
- Melhorias futuras, sem compromisso de prazo: provedor generativo externo,
  mediante aprovação e verificação de custo, termos e privacidade; paráfrases
  distantes que a busca ainda não resolve; ampliação da integração com
  diagnósticos.
- Detalhes, limites e avaliações em `docs/assistant/`.

## M09+ — Expansão guiada por uso

- Avaliar SNMP, topologia, agentes remotos e expansão de formatos/cobertura em propostas separadas, considerando autorização, plataforma, custo operacional e privacidade.

As milestones futuras são propostas, não funcionalidades já disponíveis nem compromissos de prazo.
