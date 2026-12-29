# Changelog

As mudanças relevantes do NetAtlas são registradas aqui. O projeto ainda não publicou uma versão.

## Unreleased — Atlas Conhecimento

- O Atlas responde sem modelo de linguagem: respostas estruturadas montadas com
  artigos, protocolos, glossário e diagramas existentes, mais referências do
  livro. `POST /api/v1/atlas/knowledge/answer`, `netatlas knowledge answer`.
- Busca semântica local opcional (extra `semantic`, `netatlas knowledge embed`)
  combinada com a busca textual, que continua disponível sozinha.
- Valores escritos na pergunta ("10% de perda") e resultados de diagnóstico usam
  a interpretação determinística existente.
- **Mudança de padrão:** `NETATLAS_ATLAS_AI_ENABLED` agora é `false`. O Ollama
  deixou de ser usado por padrão; a integração continua como experimental.

## Unreleased — Área educacional interativa

- Grupos Conhecimento (Aprender, Protocolos, Laboratórios, Glossário,
  Referências) e Suporte (Central de ajuda) na navegação, com rotas diretas.
- 78 artigos originais em 11 categorias, com abordagem top-down, diagramas
  interativos de camadas, encapsulamento, cabeçalhos, sequências e topologias.
- Biblioteca de 26 protocolos, com portas apresentadas como convenção e
  "não usa portas" quando o protocolo não usa portas.
- 17 laboratórios simulados no navegador e 12 experimentos reais que reutilizam
  os formulários, limites e o consentimento das ferramentas.
- Interpretação determinística dos resultados de diagnóstico: o silêncio a ICMP
  não é tratado como "desligado", e uma porta aberta não é tratada como "vulnerável".
- Links "Aprenda com esta ferramenta" em todas as telas; glossário com 118
  termos; 113 referências verificadas.
- Central de ajuda com visão geral, guias das 13 ferramentas e 12 roteiros de
  solução de problemas.
- Seleção de tipos de registro DNS no diagnóstico de protocolos.
- Markdown interpretado por um subconjunto próprio, sem HTML bruto; testes de
  conteúdo, simulações, interpretação, navegação, acessibilidade e largura móvel.

## Unreleased — Redesign do frontend

- Interface clara com a identidade visual oficial: paleta sálvia/off-white/rosa
  queimado em tokens CSS, DM Sans empacotada localmente e mono para dados técnicos.
- Logo oficial na sidebar e no login; favicon, ícones PNG e apple-touch-icon
  derivados do símbolo original; título do navegador "NetAtlas".
- Painel reorganizado como a referência (quatro indicadores, gráfico de latência
  com eixos e tooltip, alertas abertos, dispositivos encontrados).
- Navegação com Sub-redes, Rotas, Conectividade, Latência e perda, Serviços e
  protocolos, Histórico, Alertas e Ajuda, todas sobre endpoints existentes.
- Diagnósticos no formato formulário/resultado/histórico; estados de sucesso,
  falha e inconclusivo com indicador e texto.
- Ponte de testes do navegador passa a transportar corpos binários sem perda.

## M08 Frontend & Dashboard

- Dashboard React com navegação lateral e oito telas operacionais.
- Componentes acessíveis, tabelas equivalentes aos gráficos, estados vazios e erros explícitos.
- Sessão somente em memória e assets de produção servidos pela API com CSP restritiva.
- Adaptadores do motor existente para classificação IP, CIDR, VLSM e filtros PCAP;
  consulta autenticada de redes e limites, sem alteração de autorização pelo frontend.
- Testes unitários, navegador/ASGI sem rede, acessibilidade axe, build e CI do frontend.

## M07 Backend & Persistence

- Adicionada API REST FastAPI opcional com OpenAPI e autenticação Bearer.
- Persistência SQLite privada para dispositivos, diagnósticos, métricas, eventos,
  alertas e configurações, reutilizando os motores M01–M06.
- Bind local, escopo de rede no servidor, limites, timeouts, proteção de erros
  e concorrência; endpoints e limites documentados em docs/backend-api.md.
- Cobertura offline de API, persistência, autorização, falhas e segurança.
- Revisão M07: autorização do intervalo UDP do traceroute, limites e política
  local também nos preflights CORS e tradução de timeout de subprocesso para 504.

## M00 Foundation

- Criada a estrutura Python `src` e a CLI inicial com ajuda e versão.
- Adicionados testes, configuração de Ruff e automações de qualidade e segurança.
- Documentados arquitetura, requisitos, desenvolvimento, contribuição e escopo de segurança.
