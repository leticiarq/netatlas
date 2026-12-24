# Changelog

As mudanças relevantes do NetAtlas são registradas aqui. O projeto ainda não publicou uma versão.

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
