# Contribuindo

Contribuições são bem-vindas. Antes de começar uma alteração ampla, abra uma issue para alinhar o problema e o escopo. Mantenha cada contribuição compatível com o roadmap e com os princípios em [docs/architecture.md](docs/architecture.md).

## Ambiente

Use Python 3.12 e instale o projeto em modo editável com as ferramentas de desenvolvimento:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[api,dev]'
```

## Antes de abrir uma contribuição

```bash
pytest
ruff check .
ruff format --check .
pip-audit
```

Inclua testes para comportamentos novos ou alterados e atualize a documentação quando comandos, requisitos ou decisões de arquitetura mudarem. Não inclua saídas que contenham endereços, nomes ou outros dados de redes reais.

## Segurança e autorização

Não adicione funcionalidades que examinem redes sem documentar claramente o escopo e a autorização necessária. Consulte [SECURITY.md](SECURITY.md) para reportar vulnerabilidades sem exposição pública prematura.
