# Changelog

As mudanças relevantes do NetAtlas são registradas aqui. O projeto ainda não publicou uma versão.

## Unreleased — M07 Backend & Persistence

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
