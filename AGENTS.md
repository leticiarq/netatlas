# Instruções do repositório

## Escopo

- Siga a milestone ativa em `ROADMAP.md`; não implemente itens de milestones futuras sem solicitação.
- Mantenha o produto em `src/netatlas/`, os testes em `tests/`, documentação em `docs/` e experimentos em `labs/`.
- Não adicione módulos vazios, dependências de runtime ou infraestrutura até existir uma necessidade concreta.

## Qualidade

- Compatibilidade mínima: Python 3.12.
- Use type hints nas interfaces públicas e mensagens de erro claras.
- Prefira biblioteca padrão e funções pequenas; explique decisões não óbvias na documentação.
- Para mudanças de comportamento, inclua testes automatizados.
- Antes de concluir, execute `pytest`, `ruff check .` e `ruff format --check .` quando as ferramentas estiverem disponíveis. Não declare checks como executados sem evidência.
- Nunca inclua credenciais, tokens, dados de rede reais ou arquivos PCAP sensíveis.

## Segurança de rede

Qualquer funcionalidade futura de rede deve operar somente em alvos próprios ou explicitamente autorizados, minimizar privilégios e documentar seu tráfego e impacto. Não faça operações de rede como parte dos checks do repositório.
