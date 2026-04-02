# FinTrack — Finance Data Processing & Access Control API

A Django REST Framework backend for a finance dashboard system with role-based access control, financial record management, and aggregated analytics.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | Django 5.x + Django REST Framework |
| Auth | JWT via `djangorestframework-simplejwt` |
| API Docs | `drf-spectacular` (Swagger UI + ReDoc) |
| Filtering | `django-filter` |
| Database | SQLite (dev) — swap to PostgreSQL in prod |
| Config | `python-decouple` (.env file) |

---

## Project Structure

```
fintrack/                     ← Django project config
  settings.py                 ← All settings (JWT, DRF, Spectacular)
  urls.py                     ← Root URL router
  exceptions.py               ← Unified error response envelope

apps/
  users/                      ← User model, roles, auth, permissions
    models.py                 ← Custom User (email login, role field)
    serializers.py
    views.py
    services.py               ← Business logic
    permissions.py            ← IsAdmin, IsAnalystOrAdmin, IsActiveUser
    urls/
      auth_urls.py            ← /api/v1/auth/*
      user_urls.py            ← /api/v1/users/*

  records/                    ← Financial records + categories
    models.py                 ← FinancialRecord (soft delete), Category
    serializers.py
    views.py
    services.py
    filters.py                ← Date, amount, type, category filters
    urls.py                   ← /api/v1/records/*

  dashboard/                  ← Aggregation / analytics
    services.py               ← ORM aggregations (Sum, TruncMonth, etc.)
    views.py
    urls.py                   ← /api/v1/dashboard/*
```

---

## Setup

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd fintrack

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env            # edit SECRET_KEY etc.

# 5. Run migrations
python manage.py migrate

# 6. Create a superuser (Admin role)
python manage.py createsuperuser

# 7. Start the server
python manage.py runserver
```

---

## API Endpoints

### Auth  `/api/v1/auth/`
| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/register/` | Create account (default role: Viewer) | Public |
| POST | `/login/` | Obtain JWT access + refresh tokens | Public |
| POST | `/token/refresh/` | Refresh access token | Public |
| POST | `/logout/` | Blacklist refresh token | Authenticated |
| POST | `/change-password/` | Change own password | Authenticated |

### Users  `/api/v1/users/`
| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/me/` | Get own profile | Authenticated |
| PATCH | `/me/` | Update own name | Authenticated |
| GET | `/` | List all users | Admin |
| GET | `/<id>/` | Get user by id | Admin |
| PATCH | `/<id>/` | Update role / status | Admin |
| DELETE | `/<id>/` | Deactivate user | Admin |

### Records  `/api/v1/records/`
| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/` | List records (paginated, filterable) | Authenticated |
| POST | `/` | Create record | Analyst, Admin |
| GET | `/<id>/` | Retrieve record | Authenticated |
| PATCH | `/<id>/` | Update record | Analyst, Admin |
| DELETE | `/<id>/` | Soft-delete record | Admin |
| GET | `/categories/` | List categories | Authenticated |
| POST | `/categories/` | Create category | Admin |
| GET | `/categories/<id>/` | Get category | Authenticated |
| PATCH | `/categories/<id>/` | Update category | Admin |
| DELETE | `/categories/<id>/` | Delete category | Admin |

**Record filters** (query params): `type`, `category`, `date_from`, `date_to`, `amount_min`, `amount_max`, `search`, `ordering`

### Dashboard  `/api/v1/dashboard/`
| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/summary/` | Total income, expenses, net balance | Authenticated |
| GET | `/category-breakdown/` | Totals grouped by category | Authenticated |
| GET | `/trends/monthly/?months=12` | Monthly trends | Analyst, Admin |
| GET | `/trends/weekly/?weeks=8` | Weekly trends | Analyst, Admin |
| GET | `/recent-activity/?limit=10` | Latest N records | Authenticated |

> **Viewer scope**: Viewers see only their own records across all endpoints.
> **Analyst/Admin scope**: See all records system-wide.

---

## API Docs (Swagger UI)

Once the server is running:
- Swagger UI → http://localhost:8000/api/docs/
- ReDoc      → http://localhost:8000/api/redoc/
- Raw schema → http://localhost:8000/api/schema/

Click **Authorize** in Swagger UI and enter: `Bearer <your_access_token>`

---

## Roles & Permissions

| Action | Viewer | Analyst | Admin |
|--------|--------|---------|-------|
| View own records | ✅ | ✅ | ✅ |
| View all records | ❌ | ✅ | ✅ |
| Create / update records | ❌ | ✅ | ✅ |
| Delete records (soft) | ❌ | ❌ | ✅ |
| Monthly / weekly trends | ❌ | ✅ | ✅ |
| Manage users | ❌ | ❌ | ✅ |
| Manage categories | ❌ | ❌ | ✅ |

---

## Response Format

All responses follow a consistent envelope:

```json
{ "success": true,  "data": { ... } }
{ "success": true,  "message": "...", "data": { ... } }
{ "success": false, "message": "...", "errors": { ... } }
```

---

## Assumptions & Tradeoffs

- **SQLite** is used for development simplicity. Replace with PostgreSQL for production by updating `DATABASES` in `settings.py`.
- **Soft delete** is implemented on `FinancialRecord` via `is_deleted` flag. Hard delete is not exposed via the API; only admins can soft-delete.
- **Viewer scoping** is enforced in the service layer (`DashboardService._base_qs`), not at the DB level. This keeps the logic explicit and easy to audit.
- **JWT blacklisting** on logout requires the `token_blacklist` app and uses the refresh token. Access tokens remain valid until expiry (1 hour).
- **No rate limiting** is implemented; add `django-ratelimit` or an API gateway for production.