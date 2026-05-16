# 🚀 Multi-Tenant SaaS Boilerplate

A production-ready, high-performance multi-tenant SaaS backend built with **FastAPI**, **PostgreSQL**, **SQLAlchemy**, and **Docker**.

## ✨ Features

- **Multi-Tenancy** — Row-level isolation; each organization sees only its own data
- **JWT Authentication** — Secure access & refresh token flow
- **Role-Based Access Control** — `superadmin`, `admin`, `member` roles per organization
- **Automated API Docs** — Swagger UI + ReDoc out of the box
- **Async FastAPI** — High-performance async endpoints
- **Alembic Migrations** — Version-controlled database schema
- **Docker Compose** — One-command local setup
- **pytest** — Full test suite included

## 🏗️ Architecture

```
saas-boilerplate/
├── app/
│   ├── api/v1/endpoints/     # Route handlers
│   ├── core/                 # Config, security, dependencies
│   ├── db/                   # Database session & base
│   ├── models/               # SQLAlchemy ORM models
│   ├── schemas/              # Pydantic request/response schemas
│   └── services/             # Business logic layer
├── tests/                    # pytest test suite
├── scripts/                  # DB seed & utility scripts
├── alembic/                  # Database migrations
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## 🚀 Quick Start (VS Code / Local)

### Prerequisites
- Python 3.11+
- Docker & Docker Compose
- VS Code (recommended extensions: Python, REST Client)

### 1. Clone & Setup

```bash
git clone <your-repo-url>
cd saas-boilerplate
cp .env.example .env
```

### 2. Start with Docker (Recommended)

```bash
docker-compose up --build
```

API available at: http://localhost:8000  
Swagger Docs: http://localhost:8000/docs  
ReDoc: http://localhost:8000/redoc

### 3. Run Locally Without Docker

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start PostgreSQL (ensure it's running locally or use Docker just for DB)
docker-compose up db -d

# Run migrations
alembic upgrade head

# Seed initial data
python scripts/seed.py

# Start server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 🔐 Authentication Flow

```
POST /api/v1/auth/register     → Create user + organization
POST /api/v1/auth/login        → Get access + refresh tokens
POST /api/v1/auth/refresh      → Rotate tokens
POST /api/v1/auth/logout       → Invalidate refresh token
```

## 👥 Multi-Tenancy Model

Each **Organization** is a tenant. Users belong to one or more organizations with a specific **role**:

| Role        | Permissions                          |
|-------------|--------------------------------------|
| superadmin  | Full system access (platform admin)  |
| admin       | Manage org users, settings           |
| member      | Read/write own org's data            |

Data isolation is enforced at the **service layer** — every query filters by `organization_id` automatically.

## 📡 API Endpoints

| Method | Endpoint                              | Description              | Auth Required |
|--------|---------------------------------------|--------------------------|---------------|
| POST   | /api/v1/auth/register                 | Register + create org    | No            |
| POST   | /api/v1/auth/login                    | Login                    | No            |
| POST   | /api/v1/auth/refresh                  | Refresh tokens           | No            |
| GET    | /api/v1/users/me                      | Get current user         | Yes           |
| PUT    | /api/v1/users/me                      | Update profile           | Yes           |
| GET    | /api/v1/organizations/me              | Get current org          | Yes           |
| GET    | /api/v1/organizations/me/members      | List org members         | Admin+        |
| POST   | /api/v1/organizations/me/invite       | Invite member            | Admin+        |
| DELETE | /api/v1/organizations/me/members/{id} | Remove member            | Admin+        |
| GET    | /api/v1/projects/                     | List projects (tenant)   | Yes           |
| POST   | /api/v1/projects/                     | Create project           | Admin+        |
| GET    | /api/v1/projects/{id}                 | Get project              | Yes           |
| PUT    | /api/v1/projects/{id}                 | Update project           | Admin+        |
| DELETE | /api/v1/projects/{id}                 | Delete project           | Admin+        |

## 🧪 Running Tests

```bash
# With Docker
docker-compose exec api pytest tests/ -v

# Locally
pytest tests/ -v --cov=app
```

## 🌍 Environment Variables

See `.env.example` for all variables. Key ones:

| Variable              | Description                      |
|-----------------------|----------------------------------|
| DATABASE_URL          | PostgreSQL connection string     |
| SECRET_KEY            | JWT signing secret (keep safe!)  |
| ACCESS_TOKEN_EXPIRE   | Access token TTL in minutes      |
| REFRESH_TOKEN_EXPIRE  | Refresh token TTL in days        |

## 📦 Tech Stack

- **FastAPI** — Modern, fast Python web framework
- **PostgreSQL** — Relational database with JSONB support
- **SQLAlchemy 2.0** — Async ORM
- **Alembic** — Schema migrations
- **Pydantic v2** — Data validation
- **python-jose** — JWT tokens
- **passlib + bcrypt** — Password hashing
- **Docker + Docker Compose** — Containerization
- **pytest + httpx** — Testing
