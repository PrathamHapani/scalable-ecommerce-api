# Scalable E-Commerce API

A maintainable, production-oriented e-commerce backend built with **FastAPI**, **PostgreSQL**, **Redis/ARQ**, and **Paystack**.

**Author:** Pratham Hapani  
**Repository:** https://github.com/PrathamHapani/scalable-ecommerce-api

## Features

- JWT authentication with access/refresh tokens and Redis-backed logout blacklist
- Customer and vendor onboarding with OTP email verification
- Product catalog with search, pagination, images, and reviews
- Cart management and checkout
- Order tracking for customers and vendor sales dashboards
- Paystack payment initialization and verification
- Background jobs via Redis/ARQ (OTP email, order items, stock updates)
- Health checks for database and Redis
- Rate limiting on sensitive auth endpoints
- Docker Compose for local infrastructure

## Technology Stack

| Layer | Technology |
|-------|------------|
| API | FastAPI, Pydantic, Uvicorn |
| ORM / DB | SQLAlchemy 2, PostgreSQL, Alembic |
| Auth | PyJWT, Passlib |
| Cache / Jobs | Redis, ARQ |
| Payments | Paystack (Stripe helper present but unused by default) |
| Testing | pytest, httpx, pytest-asyncio |
| Packaging | Poetry |
| Containers | Docker, Docker Compose |

## Architecture

Request flow:

```
HTTP Router (api/endpoints)
  → Auth dependencies (core/tokens)
  → Service layer (services)
  → CRUD layer (crud)
  → SQLAlchemy models / PostgreSQL (models)
  → Optional ARQ jobs (task_queue)
```

### Folder Structure

```text
scalable-ecommerce-api/
├── alembic/                 # Database migrations
├── api/
│   ├── dependencies/        # Service DI factories
│   └── endpoints/           # HTTP routers
├── core/                    # Config, DB, auth, cache, payments, errors
├── crud/                    # Data-access layer
├── models/                  # SQLAlchemy models
├── schemas/                 # Pydantic request/response schemas
├── services/                # Business logic
├── task_queue/              # ARQ worker + cron jobs
├── tests/                   # Automated tests
├── utils/                   # Helpers (password, OTP, email, SKU)
├── main.py                  # Application entrypoint
├── compose.yaml             # Local docker services
├── Dockerfile
├── pyproject.toml
└── README.md
```

## Getting Started

### Prerequisites

- Python **3.10–3.12** recommended (3.13 may fail building some native deps on Windows)
- Poetry
- PostgreSQL
- Redis
- Docker (optional)
- Paystack account (for live payments)

### Installation

1. **Clone the repository**

```sh
git clone https://github.com/PrathamHapani/scalable-ecommerce-api.git
cd scalable-ecommerce-api
```

2. **Install dependencies**

```sh
poetry install
```

3. **Configure environment**

```sh
cp .env.sample .env
```

Update `.env` with your database, JWT, Redis, mail, and Paystack values.

4. **Start infrastructure (optional Docker Compose)**

```sh
docker compose up -d db redis
```

5. **Run migrations**

```sh
poetry run alembic upgrade head
```

6. **Start the API**

```sh
poetry run uvicorn main:app --reload
```

API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

7. **Start the background worker** (separate terminal)

```sh
poetry run arq task_queue.main.WorkerSettings
```

## Environment Variables

See `.env.sample` for the full list. Important variables:

| Variable | Description |
|----------|-------------|
| `SQLALCHEMY_DATABASE_URL` | Primary PostgreSQL URL |
| `TEST_SQLALCHEMY_DATABASE_URL` | Test database URL |
| `JWT_SECRET_KEY` | Strong secret for JWT signing |
| `ALGORITHM` | Usually `HS256` |
| `ACCESS_TOKEN_EXPIRY_TIME` | Access token lifetime in **minutes** |
| `REFRESH_TOKEN_EXPIRY_TIME` | Refresh token lifetime in **days** |
| `REDIS_HOST` / `REDIS_PORT` | Redis connection |
| `PAYSTACK_SECRET_KEY` | Paystack secret key |
| `PAYSTACK_CALLBACK_URL` | Payment callback/verify URL |
| `MAIL_FROM` / `MAIL_SECRET_KEY` | SMTP sender credentials |
| `CORS_ORIGINS` | Comma-separated origins or `*` |

Never commit real `.env` files or secrets.

## Authentication

1. `POST /auth/register` with email, password, and `default_role` (`customer` or `vendor`)
2. Verify via `POST /auth/verify` using OTP
3. Login with `POST /auth/login` (OAuth2 password form; username = email)
4. Send `Authorization: Bearer <access_token>` on protected routes
5. Create role profile:
   - Customer: `POST /customer/`
   - Vendor: `POST /vendor/`
6. Refresh tokens with `POST /auth/refresh-token`
7. Logout with `POST /auth/logout`

## API Overview

| Area | Examples |
|------|----------|
| Auth | `/auth/register`, `/auth/login`, `/auth/me` |
| Profiles | `/customer/`, `/vendor/` |
| Products | `/products`, `/products/me`, `/products/{id}` |
| Reviews | `/products/add-review`, `/products/edit-review/{id}` |
| Cart | `/cart/add`, `/cart/summary`, `/cart/checkout` |
| Payments | `/cart/verify-payment/{payment_ref}` |
| Orders | `/order/me`, `/order/vendor/`, `/order/` (superuser) |
| Health | `/monitoring/health` |

A Postman collection is included: `ecommerce.postman_collection.json`.

### Checkout example

```http
POST /cart/checkout
Authorization: Bearer <token>
Content-Type: application/json

{
  "payment_details": { "payment_method": "card" },
  "shipping_details": { "state": "Lagos" }
}
```

Cash checkouts create an order immediately. Card/bank transfer returns a Paystack initialization payload; verify with `/cart/verify-payment/{payment_ref}`.

## Testing

```sh
# Ensure TEST_SQLALCHEMY_DATABASE_URL is set
poetry install
poetry run pytest -vv
```

Docker-based test run:

```sh
docker compose -f docker-compose_unit_test.yml up --build --abort-on-container-exit
```

## Production Deployment Notes

1. Set `ENVIRONMENT=production` and `DEBUG=false`
2. Use a strong unique `JWT_SECRET_KEY`
3. Restrict `CORS_ORIGINS` to your frontend domains
4. Run migrations before starting the app: `alembic upgrade head`
5. Run API and ARQ worker as separate processes/services
6. Put PostgreSQL and Redis behind private networking
7. Configure real SMTP and Paystack credentials
8. Prefer multiple API replicas behind a load balancer; Redis blacklist supports horizontal scaling
9. Monitor `/monitoring/health` and application logs (`application.log`)

### Docker

```sh
docker compose up --build
```

`compose.yaml` starts PostgreSQL, Redis, the API, and the queue worker.

## License

This project is licensed under the MIT License. See `LICENSE`.

## Contact

- **Pratham Hapani**
- GitHub: [https://github.com/PrathamHapani](https://github.com/PrathamHapani)
- Repository: [https://github.com/PrathamHapani/scalable-ecommerce-api](https://github.com/PrathamHapani/scalable-ecommerce-api)
