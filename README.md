![Python](https://img.shields.io/badge/Python-3.11-blue)
![Django](https://img.shields.io/badge/Django-4.2-green)
![DRF](https://img.shields.io/badge/DRF-3.14-red)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue)
![Redis](https://img.shields.io/badge/Redis-7-red)
![Celery](https://img.shields.io/badge/Celery-5.3-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

# Multi-Tenant SaaS Backend Skeleton

Enterprise-ready multi-tenant backend skeleton with organization/workspace isolation, invite flow, and tenant-based roles.

## Features

- **Multi-Tenancy**: Row-level tenant isolation using `tenant_id` foreign key approach
- **Organization Management**: Create and manage multiple organizations (tenants)
- **Invite Flow**: Email-based invite system with token acceptance
- **Role-Based Access**: Owner, Admin, Member roles per tenant
- **Tenant Isolation**: Middleware-based tenant context with `X-Tenant-ID` header
- **JWT Authentication**: Secure token-based authentication
- **API Documentation**: OpenAPI/Swagger documentation
- **Async Tasks**: Celery + Redis for background tasks (email sending)

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend Framework | Django 4.2 + Django REST Framework 3.14 |
| Database | PostgreSQL 16 |
| Cache/Queue | Redis 7 |
| Task Queue | Celery 5.3 |
| Authentication | JWT (SimpleJWT) |
| Documentation | drf-spectacular (OpenAPI 3.0) |
| Testing | pytest + pytest-django |

## Project Structure

```
.
├── compose.yml              # Docker Compose configuration
├── Dockerfile               # Application container
├── requirements.txt         # Python dependencies
├── pytest.ini               # Pytest configuration
├── .env.example             # Environment variables template
├── src/
│   ├── manage.py
│   ├── config/              # Django project settings
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── celery.py
│   │   └── wsgi.py
│   └── apps/
│       ├── users/           # Custom user model & auth
│       ├── tenants/         # Multi-tenancy core
│       │   ├── models.py    # Tenant, TenantUser, Invite
│       │   ├── middleware.py # Tenant context middleware
│       │   ├── permissions.py # Role-based permissions
│       │   └── views.py
│       └── projects/        # Tenant-scoped resource example
└── tests/                   # Test suite
```

## Data Model

```
┌─────────────┐     ┌──────────────┐     ┌─────────┐
│    User     │────>│  TenantUser  │<────│  Tenant │
└─────────────┘     │   (role)     │     └─────────┘
                    └──────────────┘           │
                                               │
                    ┌──────────────┐           │
                    │    Invite    │───────────┘
                    │  (email,     │
                    │   token)     │
                    └──────────────┘
```

**Roles:**
- `owner`: Full control over tenant (can manage members, change roles)
- `admin`: Can manage resources and invite members
- `member`: Read-only access to resources

## Quick Start

### Using Docker (Recommended)

1. **Clone and setup environment**
   ```bash
   cp .env.example .env
   ```

2. **Start all services**
   ```bash
   docker compose up --build
   ```

3. **Access the application**
   - API: http://localhost:8000
   - Swagger Docs: http://localhost:8000/api/docs/
   - ReDoc: http://localhost:8000/api/redoc/
   - MailHog (Email testing): http://localhost:8025

### Local Development

1. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or
   .\venv\Scripts\activate  # Windows
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Setup database**
   ```bash
   # Start PostgreSQL and Redis (via Docker or locally)
   docker compose up db redis -d

   # Run migrations
   cd src
   python manage.py migrate
   ```

4. **Create superuser (optional)**
   ```bash
   python manage.py createsuperuser
   ```

5. **Run development server**
   ```bash
   python manage.py runserver
   ```

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/token/` | Obtain JWT token |
| POST | `/api/v1/auth/token/refresh/` | Refresh JWT token |
| POST | `/api/v1/users/register/` | Register new user |
| GET/PUT | `/api/v1/users/me/` | Get/Update current user |

### Tenants

| Method | Endpoint | Description | Required Role |
|--------|----------|-------------|---------------|
| POST | `/api/v1/tenants/` | Create tenant | Authenticated |
| GET/PUT | `/api/v1/tenants/me/` | Get/Update current tenant | Member/Admin |
| GET | `/api/v1/tenants/my/` | List user's tenants | Authenticated |
| GET | `/api/v1/tenants/members/` | List tenant members | Member |
| PUT/DELETE | `/api/v1/tenants/members/{id}/` | Update/Remove member | Owner/Admin |

### Invites

| Method | Endpoint | Description | Required Role |
|--------|----------|-------------|---------------|
| GET/POST | `/api/v1/tenants/invites/` | List/Create invites | Admin |
| DELETE | `/api/v1/tenants/invites/{id}/` | Cancel invite | Admin |
| POST | `/api/v1/invites/accept/` | Accept invite | Authenticated |

### Projects (Tenant-scoped Resource Example)

| Method | Endpoint | Description | Required Role |
|--------|----------|-------------|---------------|
| GET | `/api/v1/projects/` | List projects | Member |
| POST | `/api/v1/projects/` | Create project | Admin |
| GET | `/api/v1/projects/{id}/` | Get project | Member |
| PUT/PATCH | `/api/v1/projects/{id}/` | Update project | Admin |
| DELETE | `/api/v1/projects/{id}/` | Delete project | Admin |

## Usage Example

### 1. Register and Get Token

```bash
# Register
curl -X POST http://localhost:8000/api/v1/users/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "user1",
    "password": "securepass123",
    "password_confirm": "securepass123"
  }'

# Get token
curl -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "securepass123"}'
```

### 2. Create Tenant

```bash
curl -X POST http://localhost:8000/api/v1/tenants/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"name": "My Organization"}'
```

### 3. Access Tenant Resources

```bash
# Use X-Tenant-ID header for tenant-scoped requests
curl http://localhost:8000/api/v1/projects/ \
  -H "Authorization: Bearer <access_token>" \
  -H "X-Tenant-ID: <tenant_uuid>"
```

### 4. Invite Members

```bash
curl -X POST http://localhost:8000/api/v1/tenants/invites/ \
  -H "Authorization: Bearer <access_token>" \
  -H "X-Tenant-ID: <tenant_uuid>" \
  -H "Content-Type: application/json" \
  -d '{"email": "newmember@example.com", "role": "member"}'
```

### 5. Accept Invite

```bash
curl -X POST http://localhost:8000/api/v1/invites/accept/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"token": "<invite_token>"}'
```

## Running Tests

```bash
# Run all tests
docker compose exec api pytest

# Run with coverage
docker compose exec api pytest --cov=apps --cov-report=html

# Run specific test file
docker compose exec api pytest tests/tenants/test_tenants.py

# Local development
cd src && pytest
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| DEBUG | Debug mode | True |
| SECRET_KEY | Django secret key | (dev key) |
| DATABASE_URL | PostgreSQL connection URL | postgres://... |
| REDIS_URL | Redis connection URL | redis://redis:6379/0 |
| ALLOWED_HOSTS | Allowed hosts | * |
| EMAIL_HOST | SMTP host | mailhog |
| EMAIL_PORT | SMTP port | 1025 |
| FRONTEND_URL | Frontend URL for invite links | http://localhost:3000 |
| INVITE_TOKEN_EXPIRY_HOURS | Invite expiry time | 72 |

## Architecture Decisions

### Row-Level Multi-Tenancy

We chose row-level isolation (`tenant_id` foreign key) over schema-based isolation for this PoC because:

1. **Simpler setup**: No need for `django-tenants` library
2. **Easier migrations**: Single schema means simpler database management
3. **Flexible**: Users can belong to multiple tenants
4. **Good enough**: For most SaaS applications, row-level isolation is sufficient

### Tenant Context via Header

The `X-Tenant-ID` header approach:
- Allows users to switch between tenants easily
- Works well with SPAs and mobile apps
- Stateless (no session-based tenant storage)

## Future Enhancements

- [ ] Schema-based multi-tenancy option
- [ ] Subscription/billing integration
- [ ] Custom domain per tenant
- [ ] Audit logging
- [ ] Rate limiting per tenant
- [ ] Tenant settings/configuration

## License

MIT License - See LICENSE file for details.
