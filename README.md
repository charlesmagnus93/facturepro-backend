# FacturePro Backend

Backend API for FacturePro SaaS.

## Stack

- FastAPI
- PostgreSQL
- SQLAlchemy

## Run

```bash
uvicorn app.main:app --reload
```

## Database migrations

Create migration:

```bash
alembic revision --autogenerate -m "message"
```

Appliquer migration:

```bash
alembic upgrade head
```

Voir historique migrations:

```bash
alembic history
```

Revenir en arrière:

```bash
alembic downgrade base
```

## Tests

Les tests vident leur base : utilisez une base dédiée, dont le nom finit par `_test`.

```bash
docker compose exec db createdb -U admin facturepro_test
pip install -r requirements-dev.txt
python -m pytest
```
