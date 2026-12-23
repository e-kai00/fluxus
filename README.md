# Fluxus

A financial data analysis tool for identifying market correlations.

**Status:** In active development.

## Tech stack

- Python 3.12
- PostgreSQL
- SQLAlchemy (async)
- Alembic
- Docker Compose
- Pytest

## Data sources

- [Alpaca](https://alpaca.markets/) — market data
- [FRED](https://fred.stlouisfed.org/) — economic data (planned integration)

## Local setup

Create a virtual environment and install dependencies:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
```

Copy `.env.example` to `.env` and configure your API credentials and database settings.

Start PostgreSQL and apply migrations:

```sh
docker compose up -d --wait
alembic upgrade head
```

## Testing

```sh
python -m pytest
ruff check .
```

Database integration tests require a separate, migrated PostgreSQL database configured via `FLUXUS_TEST_DATABASE_URL`.