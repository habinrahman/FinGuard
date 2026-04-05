## ⚡ Quick Run

```bash
git clone https://github.com/habinrahman/FinGuard.git
cd FinGuard/finguard-backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
---

## 2) Add a short “Demo Credentials / Roles” note

```md
## 🔐 Roles & Demo

- VIEWER → read-only access
- ANALYST → read + analytics
- ADMIN → full access (create/update/delete)

> To test full functionality, use an ADMIN user (update role via DB or API), then login again to refresh the JWT.

# FinGuard — FastAPI Backend

FinGuard is a production-oriented REST API for **personal and organizational financial tracking**. It gives authenticated users a secure place to record income and expenses, enforce **role-based access control (RBAC)**, and expose **aggregated dashboard analytics**—without mixing HTTP concerns with business rules or database access.

**Problems it addresses**

- Centralized, validated financial transactions per user (and admin-wide visibility where appropriate).
- Strong authentication (bcrypt-hashed passwords, JWT access tokens) and clear authorization boundaries.
- Consistent API contracts via Pydantic and predictable HTTP semantics for clients and recruiters reviewing the codebase.

**Key capabilities**

- **RBAC** with explicit permissions (`read`, `write`, `delete`, `manage_users`, `analytics`).
- **Financial records** with filtering, pagination, and **soft delete** (`is_deleted`).
- **Dashboard** endpoints using **optimized SQL aggregates** (single-query summaries, grouped breakdowns, recent rows).

---
## 🔥 Highlights

- Production-style FastAPI backend with clean layered architecture
- Secure JWT authentication with direct bcrypt hashing (no passlib issues)
- Role-Based Access Control (RBAC) with fine-grained permissions
- Financial analytics using optimized SQL aggregation queries
- Clean separation of concerns (routes → services → models)
- Fully documented APIs via Swagger (OpenAPI)

##  📸API Demo Flow

1. Register a new user → `POST /auth/register`
2. Login → `POST /auth/login`
3. Copy access token
4. Authorize via Swagger UI
5. Create financial records → `POST /records`
6. Fetch records with filters → `GET /records`
7. View dashboard analytics → `/dashboard/*`

This demonstrates full authentication + RBAC + analytics flow.

## 💡 What Makes This Project Strong

- Handles real-world backend concerns (auth, RBAC, validation, aggregation)
- Uses service-layer architecture instead of mixing logic in routes
- Avoids common pitfalls like password storage mistakes and generic error masking
- Implements soft delete and scoped queries for data safety
- Designed for scalability and maintainability

## Architecture

The codebase follows a **layered layout** with a single direction of dependencies (routes → services → models/DB).

| Layer | Location | Responsibility |
|--------|-----------|------------------|
| **API / routes** | `app/api/` | HTTP endpoints, status codes, dependency injection (`Depends`), thin orchestration. |
| **Services** | `app/services/` | Business logic, query composition, cross-user scoping rules, transactions (`commit`/`refresh`). |
| **Models** | `app/models/` | SQLAlchemy ORM entities, relationships, PostgreSQL-native enums. |
| **Schemas** | `app/schemas/` | Pydantic request/response models and shared field types (e.g. positive amounts). |
| **Core** | `app/core/` | Settings (`pydantic-settings`), JWT helpers, password hashing, shared HTTP error factories. |
| **DB** | `app/db/` | `Base`, engine, `SessionLocal`, `get_db()` generator for request-scoped sessions. |
| **Utils** | `app/utils/` | RBAC permission map and `require_permission()` FastAPI dependencies. |

**Separation of concerns**

- Routes do not embed SQL or hashing logic; they delegate to services and dependencies.
- `get_current_user` (`app/api/deps.py`) resolves the JWT to a live `User` row (including `is_active`).
- `app/utils/permissions.py` centralizes the role → permission matrix so enforcement stays consistent across routers.

---

## Tech Stack

- **FastAPI** — async-capable ASGI app, OpenAPI/Swagger docs.
- **PostgreSQL** — primary store; connection string is built from `DB_*` settings (compatible with **Supabase** and other hosted Postgres).
- **SQLAlchemy 2.x** — ORM, typed `Mapped` columns, session-per-request.
- **JWT** — **python-jose** (`HS256`), signed with `SECRET_KEY`.
- **bcrypt** — **direct** `bcrypt.hashpw` / `bcrypt.checkpw` (no passlib).
- **Pydantic v2** — validation, settings, response models.

---

## Authentication

### Register (`POST /auth/register`)

1. Client sends `email` and `password` (validated by Pydantic).
2. Service normalizes email to lowercase, rejects duplicates (`EmailAlreadyRegisteredError` → **409**).
3. Password is hashed **once** with bcrypt; only the hash is persisted on `User.password_hash`.
4. Response returns **201** and a public user payload (no password fields).

### Login (`POST /auth/login`)

1. Client sends `email` and `password`.
2. Service loads the user by email and verifies the password with `bcrypt.checkpw`.
3. On success, the API issues a **JWT access token** via `create_access_token`.

### JWT payload and usage

- **Claims embedded at login:** `sub` (user id as string), `user_id` (int), `role` (string enum value), plus standard `iat` / `exp`.
- **Usage:** Send `Authorization: Bearer <token>` on protected routes. `get_current_user` decodes the token, loads the user from the database, and rejects missing/inactive users.

### Expiration

- Controlled by **`ACCESS_TOKEN_EXPIRE_MINUTES`** (default in code: **24 hours**). Tokens are stateless; revocation is effectively “change password / deactivate user” at the application level unless you add a blocklist later.

---

## Role-Based Access Control (RBAC)

### Roles

| Role | Typical use |
|------|-------------|
| **VIEWER** | Read-only access to own data where `read` is required. |
| **ANALYST** | Read financial data and use **analytics** endpoints; cannot mutate records or manage users unless granted a higher role. |
| **ADMIN** | Full permission set; may scope list/analytics queries to another user via `for_user_id`. |

### Permissions

Defined in `app/utils/permissions.py` and mapped per role:

| Permission | Meaning in this API |
|------------|---------------------|
| `read` | e.g. `GET /users/me`, `GET /records` (own scope). |
| `write` | Create/update financial records (`POST` / `PUT /records`). |
| `delete` | Soft-delete records (`DELETE /records/{id}`). |
| `analytics` | Dashboard summary, category breakdown, recent transactions. |
| `manage_users` | List users, change roles (`GET /users`, `PATCH /users/{id}/role`). |

### Enforcement

1. Protected routes use `Depends(require_permission("<permission>"))`.
2. `require_permission` chains `get_current_user` and raises **403** with a stable message if the role lacks the permission.
3. **Data scoping** is enforced again in services: non-admins are restricted to **their own** `user_id`; admins may pass `for_user_id` / filter by user where supported. Illegal cross-user scope raises **`InvalidRecordScopeError`** → **403** (handled in `app/main.py`).

---

## Financial Records

- **Create** — `POST /records` (requires `write`). New rows are tied to the authenticated user’s id.
- **Update** — `PUT /records/{id}` (requires `write`); partial updates via unset-field omission; empty body yields **400**.
- **Delete** — `DELETE /records/{id}` (requires `delete`). Implemented as **soft delete**: `is_deleted = true`; deleted rows are excluded from list, dashboard, and fetch/update paths.
- **Filtering** — Query params: `type` (`income` | `expense`), `category`, `start_date`, `end_date`, plus optional `for_user_id` (admin-only scope).
- **Pagination** — `limit` (1–100, default 20), `offset` (≥ 0). Response includes `total`, `limit`, `offset`, and `items`.

---

## Dashboard APIs

All dashboard routes require the **`analytics`** permission.

- **`GET /dashboard/summary`** — **Single aggregate query** returning `total_income`, `total_expense`, and `net_balance` over non-deleted rows in scope.
- **`GET /dashboard/category-breakdown`** — Expenses grouped **by category** with `total_amount` per category.
- **`GET /dashboard/recent`** — Latest non-deleted records by `created_at`, with configurable `limit` (1–50, default 10).

Optional **`for_user_id`** (admins only) scopes analytics to one user; others receive **403** if they attempt to query another user’s data.

---

## API Endpoints

Base URL is your deployment origin (e.g. `http://127.0.0.1:8000`). OpenAPI lives at **`/docs`**.

### Auth

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| `POST` | `/auth/register` | Create account; default role **VIEWER** | Public |
| `POST` | `/auth/login` | Returns JWT `access_token` | Public |

### Users

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| `GET` | `/users/me` | Current user profile | Authenticated + **`read`** |
| `GET` | `/users` | List all users | Authenticated + **`manage_users`** |
| `PATCH` | `/users/{id}/role` | Update a user’s role | Authenticated + **`manage_users`** |

### Records

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| `POST` | `/records` | Create a financial record | Authenticated + **`write`** |
| `GET` | `/records` | List/filter/paginate records | Authenticated + **`read`** |
| `PUT` | `/records/{id}` | Update a record | Authenticated + **`write`** |
| `DELETE` | `/records/{id}` | Soft-delete a record (**204** on success) | Authenticated + **`delete`** |

### Dashboard

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| `GET` | `/dashboard/summary` | Income, expense, net balance | Authenticated + **`analytics`** |
| `GET` | `/dashboard/category-breakdown` | Expense totals by category | Authenticated + **`analytics`** |
| `GET` | `/dashboard/recent` | Recent transactions | Authenticated + **`analytics`** |

### Health

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| `GET` | `/health` | Liveness payload `{"status":"ok"}` | Public |

---

## Database Design

### `users`

| Column | Notes |
|--------|--------|
| `id` | Primary key, autoincrement |
| `email` | Unique, indexed, stored lowercase in app logic |
| `password_hash` | bcrypt string |
| `role` | Native Postgres enum (`VIEWER`, `ANALYST`, `ADMIN`) |
| `is_active` | Login guard |
| `created_at` | Timezone-aware, server default |

**Relationships:** one-to-many to `financial_records` (cascade delete orphans at ORM level).

### `financial_records`

| Column | Notes |
|--------|--------|
| `id` | Primary key |
| `user_id` | FK → `users.id`, indexed, `ON DELETE CASCADE` |
| `amount` | `Float`, must be positive at validation layer |
| `type` | `income` \| `expense` (native enum) |
| `category` | Indexed string |
| `date` | Business transaction date |
| `notes` | Optional long text |
| `is_deleted` | Soft-delete flag, indexed; migrated at startup on Postgres if missing |
| `created_at` | Timezone-aware audit-style timestamp |

**Indexing / performance:** FK and filter columns (`user_id`, `category`, `is_deleted`) support scoped queries and aggregates. Dashboard **summary** uses **one** `SELECT` with conditional `SUM`s instead of multiple round-trips.

---

## Validation & Error Handling

- **Input validation** — Pydantic models for bodies and query params (e.g. positive amounts, email formats, enum values, pagination bounds).
- **HTTP status codes** — **201** create, **204** delete, **400** validation/business rule messages, **401** auth failures, **403** RBAC or invalid cross-user scope, **404** missing resources, **409** duplicate email, **500** unexpected server errors, **503** database unavailable (`OperationalError`).

**Strategy**

- Route-level `HTTPException` helpers in `app/core/http_errors.py` return **safe, explicit `detail` strings** (no raw stack traces to clients).
- Registration maps `ValueError` to **400** with the real message; duplicate email paths return **409**.
- A global handler logs unexpected exceptions and responds with a **generic 500** message to avoid leaking internals, while **503** is used when Postgres is unreachable.

---

## Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd finguard-backend
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure `.env`

Create `.env` in the project root (same folder as `requirements.txt`). The app **does not** read a raw `DATABASE_URL`; it builds one from the variables below.

### 5. Run the server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On startup, SQLAlchemy **`create_all`** runs against the configured engine; on PostgreSQL, a migration-style `ALTER` ensures `financial_records.is_deleted` exists with an index.

---

## Environment Variables

| Variable | Purpose |
|----------|---------|
| `DB_HOST` | Postgres host (e.g. Supabase pooler hostname) |
| `DB_PORT` | Port (default `5432`) |
| `DB_USER` | Database user |
| `DB_PASSWORD` | Password (URL-encoded inside the built DSN) |
| `DB_NAME` | Database name (default `postgres`) |
| `DB_SSLMODE` | SSL mode for the connection string (default `require`) |
| `SECRET_KEY` | JWT signing secret (**min 32 characters** in settings) |
| `ALGORITHM` | Optional override (default `HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime (default 24h in code) |
| `ALLOW_START_WITHOUT_DB` | If `true`, app may boot without DB sync (routes will fail until DB is up) |

---

## Testing with Swagger UI

1. Open **`http://127.0.0.1:8000/docs`**.
2. **`POST /auth/register`** — create a user (starts as **VIEWER**).
3. **`POST /auth/login`** — copy `access_token` from the response.
4. Click **Authorize**, scheme **HTTPBearer**, paste: `Bearer <token>` or often just the token (depends on client; Swagger expects the token value in the bearer field).
5. Call protected endpoints (e.g. **`GET /users/me`**, **`GET /records`**).

To exercise **admin-only** or **analyst** flows, promote a user with **`PATCH /users/{id}/role`** using an existing **ADMIN** account (bootstrap the first admin via DB or a one-off script in your environment).

---

## Key Design Decisions

- **Direct bcrypt (not passlib)** — Avoids legacy passlib/bcrypt backend mismatches and the classic “72 bytes” failure mode; hashing is a thin, auditable wrapper around the maintained `bcrypt` library.
- **Service layer** — Keeps routers small, makes rules like soft-delete and admin scoping **unit-testable** and reusable.
- **RBAC via named permissions** — Roles are coarse; **permissions** are what routes declare. Adding a new endpoint means choosing one constant, not scattering string comparisons.
- **SQLAlchemy ORM** — Portable schema definitions, relationship loading, and type-safe models—while still using efficient `func.sum` / `group_by` where ORM SQL is clear and fast.

---

## Future Improvements

- **Rate limiting** and brute-force protection on `/auth/login`.
- **Email verification** and password reset flows.
- **Audit logs** for admin actions and record mutations.
- **Refresh tokens** or server-side session revocation.
- **First-party or SPA frontend** consuming this API with shared OpenAPI types.
- **Automated tests** (pytest + TestClient) for auth, RBAC matrix, and dashboard aggregates.

---

## License

MIT License 

---

## 👨‍💻  Author

Built by Habin Rahman as part of a backend engineering assignment.

This project demonstrates practical backend system design, secure authentication, and scalable API architecture.
