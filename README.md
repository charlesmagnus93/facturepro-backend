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

## Compte de démonstration

Remplit un compte à part avec des factures fictives, sans toucher aux autres. Relancez la commande pour le remettre à neuf.

```bash
docker compose exec api python -m app.scripts.demo --whatsapp "votre numéro"
```

Votre numéro est donné à tous les clients fictifs : les relances d'essai s'ouvrent vers vous. Le mot de passe est connu de tous ceux qui lisent ce code : n'utilisez cette commande que sur votre poste.

## Tests

Les tests vident leur base : utilisez une base dédiée, dont le nom finit par `_test`.

```bash
docker compose exec db createdb -U admin facturepro_test
pip install -r requirements-dev.txt
python -m pytest
```
