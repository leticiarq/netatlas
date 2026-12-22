# NetAtlas

NetAtlas é uma plataforma open source para ajudar pequenas empresas, administradores de infraestrutura e profissionais de TI a compreender, diagnosticar e acompanhar redes sob sua responsabilidade. O projeto combina uma ferramenta prática com material que ensina os fundamentos de redes usados por ela.

O repositório está na milestone **M00 — Foundation**. Neste estágio há somente a estrutura do pacote e uma CLI inicial; diagnósticos e operações de rede ainda não foram implementados.

## Requisitos

- Linux como ambiente de desenvolvimento prioritário.
- Python 3.12 ou posterior dentro da série 3.x compatível com o projeto.
- `pip` ou [uv](https://docs.astral.sh/uv/) para instalar o pacote e as ferramentas de desenvolvimento.

## Instalar e executar

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'

netatlas --help
netatlas --version
```

A instalação editável aponta o ambiente para `src/netatlas`, então mudanças no código ficam disponíveis sem reinstalar o pacote. Para usar uv, os comandos equivalentes são `uv venv` e `uv pip install -e '.[dev]'`.

## Verificações locais

```bash
pytest
ruff check .
ruff format --check .
pip-audit
```

O GitHub Actions executa os testes, lint, verificação de formatação, auditoria de dependências e detecção de segredos. Os resultados do ambiente local desta milestone estão registrados em [docs/development.md](docs/development.md).

## Escopo e segurança

O NetAtlas destina-se a redes próprias ou para as quais o operador recebeu autorização explícita. A M00 não envia tráfego de rede nem realiza descoberta. Consulte [SECURITY.md](SECURITY.md) antes de relatar uma vulnerabilidade.

## Documentação

- [Requisitos e arquitetura](docs/architecture.md)
- [Desenvolvimento e validação](docs/development.md)
- [Roadmap](ROADMAP.md)
- [Como contribuir](CONTRIBUTING.md)
- [Instruções para agentes e contribuidores](AGENTS.md)
