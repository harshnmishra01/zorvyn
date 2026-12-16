# FinTrack — Finance Data Processing & Access Control API

A Django REST Framework backend for a finance dashboard system with role-based access control, financial record management, and aggregated analytics.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | Django 6.0 + Django REST Framework |
| Auth | JWT via `djangorestframework-simplejwt` |
| API Docs | `drf-spectacular` (Swagger UI + ReDoc) |
| Filtering | `django-filter` |
| Database | SQLite by default, optional PostgreSQL |
| Config | `python-decouple` (.env file) |

---

## Run locally

This take-home project uses Python 3.12. Start with a clean checkout.

```bash
git clone https://github.com/harshnmishra01/zorvyn.git
cd zorvyn
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(48))" > .env
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo
python manage.py test
python manage.py runserver
```

Generate the local environment file only once. Existing installations must set a fresh SECRET_KEY before upgrading, which invalidates old signed tokens. Check for nonpositive amounts before applying the new database constraint. The optional seed command adds 50 synthetic entries only to an empty ledger. Sign in with the superuser to see all records.

For PostgreSQL, set POSTGRES_DB, POSTGRES_USER and POSTGRES_PASSWORD as shown in [.env.example](.env.example). The host defaults to localhost and the port to 5432. The test user needs permission to create a test database. [CI](https://github.com/harshnmishra01/zorvyn/actions) runs migrations and tests on SQLite and PostgreSQL.

## How a report is built

```mermaid
erDiagram
    USER o|--o{ FINANCIAL_RECORD : creates
    CATEGORY o|--o{ FINANCIAL_RECORD : groups
    FINANCIAL_RECORD {
        decimal amount
        string type
        date date
        boolean is_deleted
    }
```

The default manager omits deleted records. RecordService.visible_to applies the same role scope to list, detail and dashboard reads. DashboardService groups records by transaction type and calendar week or month. Public registration creates viewers. The self-service profile accepts name changes only.

### Recent activity query benchmark

The serializer reads both category and creator names. The earlier queryset joined categories but loaded a creator for each row. Joining both relations with select_related removes those extra reads.

| Returned records | Original queries (c542dda) | Revised queries |
| ---: | ---: | ---: |
| 1 | 2 | 1 |
| 10 | 11 | 1 |
| 50 | 51 | 1 |

Measured on SQLite with 50 synthetic records, each with a category and creator. Counts cover service execution and serialisation only. They exclude authentication and do not measure production latency. The [regression test](dashboard/tests.py) checks one and ten rows.

After seeding, run this in `python manage.py shell` to reproduce the counts.

```python
from django.db import connection
from django.test.utils import CaptureQueriesContext
from dashboard.services import DashboardService
from users.models import User, Role
for size in [1, 10, 50]:
    with CaptureQueriesContext(connection) as queries:
        rows = DashboardService.get_recent_activity(User(role=Role.ADMIN), limit=size)
    print(len(rows), len(queries))
```

## API Endpoints

### Auth  `/api/v1/auth/`
| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/register/` | Create account (default role: Viewer) | Public |
| POST | `/login/` | Obtain JWT access + refresh tokens | Public |
| POST | `/token/refresh/` | Refresh access token | Public |
| POST | `/logout/` | Blacklist refresh token | Valid refresh token |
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

## Response example

An empty ledger returns this payload from GET /api/v1/dashboard/summary/ for an authenticated user.

```json
{"success": true, "data": {"total_income": 0, "total_expenses": 0, "net_balance": 0, "total_records": 0}}
```

Paginated record responses carry entries under `results.data`. JWT endpoints use Simple JWT response bodies. A logout revokes the submitted refresh token. Existing access tokens expire after one hour. Weekly and monthly windows accept positive integers up to 5,200 weeks or 1,200 months. Recent activity caps the result at 50 rows.
