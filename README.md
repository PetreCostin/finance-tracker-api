# Finance Tracker API

![CI](https://github.com/PetreCostin/finance-tracker-api/actions/workflows/ci.yml/badge.svg)

A REST API for tracking personal income and expenses. Built with **FastAPI**, **SQLAlchemy 2.0** and **JWT authentication**. It also produces monthly reports.

## Features

- Register and log in with hashed passwords (bcrypt) and JWT access tokens
- Full CRUD for transactions, with filters (type, category, date range) and pagination
- Reports: monthly summary with spending per category, and a 12-month breakdown for a year
- Each user sees only their own data. Other users' IDs return `404`, so they can't be probed
- Money is stored as **integer cents** and returned as exact decimal strings (`"12.50"`), so there are no floating-point rounding errors
- Interactive OpenAPI docs at `/docs`
- Dockerfile and GitHub Actions CI (Python 3.11–3.13)

## Tech stack

FastAPI · SQLAlchemy 2.0 (typed `Mapped` models) · Pydantic v2 · PyJWT · bcrypt · SQLite (any SQLAlchemy database works through `DATABASE_URL`) · pytest

## Getting started

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs, register a user, then click **Authorize** and log in.

With Docker:

```bash
docker build -t finance-tracker-api .
docker run -p 8000:8000 -e SECRET_KEY=$(openssl rand -hex 32) finance-tracker-api
```

### Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./finance.db` | SQLAlchemy connection string |
| `SECRET_KEY` | dev value | JWT signing key (**set this in production**) |
| `ACCESS_TOKEN_MINUTES` | `60` | Token lifetime |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated allowed origins |

## API overview

| Method | Path | Description |
| --- | --- | --- |
| POST | `/auth/register` | Create an account |
| POST | `/auth/login` | Get a JWT (form fields `username`, `password`) |
| GET | `/auth/me` | Current user |
| GET | `/transactions` | List (`type`, `category`, `date_from`, `date_to`, `limit`, `offset`) |
| POST | `/transactions` | Create |
| GET / PATCH / DELETE | `/transactions/{id}` | Read, partially update, delete |
| GET | `/reports/summary?month=YYYY-MM` | Income, expenses, balance, per-category totals |
| GET | `/reports/monthly?year=YYYY` | 12-month breakdown |

Example:

```bash
curl -X POST localhost:8000/transactions \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"type":"expense","amount":"42.90","category":"groceries","date":"2026-12-01"}'
```

## Project structure

```
app/
  main.py            # app factory, CORS, routers
  config.py          # settings from environment
  database.py        # engine, session, get_db dependency
  models.py          # User, Transaction
  schemas.py         # Pydantic request/response models
  auth.py            # hashing, JWT, current-user dependency
  money.py           # Decimal <-> cents helpers
  routers/           # auth, transactions, reports
tests/               # pytest suite, in-memory SQLite per test
```

## Design decisions

- **Cents, not floats:** `0.1 + 0.2 != 0.3` in floating point, so amounts are validated as `Decimal` with at most 2 decimal places and stored as integers.
- **Aggregation in SQL:** reports use `GROUP BY` and `SUM` in the database instead of loading every row into Python.
- **Dependency injection:** `get_db` and `get_current_user` are FastAPI dependencies, so tests swap in an in-memory database with `dependency_overrides`.

## Testing

```bash
pytest -v
```

## License

MIT
