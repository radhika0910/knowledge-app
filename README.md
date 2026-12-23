# TeamBoard — B2B Knowledge Base API Platform

TeamBoard is a Django + Django REST Framework (DRF) backend powering a B2B Knowledge Base API service. Companies register to receive an auto-generated API key and JWT credentials, query curated technical Q&A entries with atomic usage logging, and platform admins monitor live usage statistics.

## Tech Stack

- **Backend:** Python 3.14, Django, Django REST Framework
- **Auth:** SimpleJWT (`djangorestframework-simplejwt`)
- **Database:** PostgreSQL 16 (via Docker) + optional PGAdmin
- **Configuration:** `python-dotenv` (`.env`)

## Project Structure

```text
knowledge-app/
├── api/
│   ├── management/commands/seed_kb.py   # Seed script for KBEntry records
│   ├── admin.py                         # Django admin registrations
│   ├── apps.py                          # Connects signals in ready()
│   ├── models.py                        # Company, KBEntry, QueryLog
│   ├── permissions.py                   # Custom IsAdminUser permission
│   ├── serializers.py                   # Request/response serializers
│   ├── signals.py                       # Auto-creates Company + API key on User creation
│   ├── tests.py                         # API & model test suite
│   ├── urls.py                          # App routes
│   └── views.py                         # Register, Login, KBQuery, AdminUsageSummary
├── teamboard/
│   ├── settings.py                      # Env-driven Postgres & JWT config
│   └── urls.py                          # Root URL configuration
├── docker-compose.yml                   # PostgreSQL & PGAdmin containers
├── requirements.txt                     # Pinned dependencies
├── .env.example                         # Environment variable template
└── TeamBoard_API.postman_collection.json
```

---

## 1. Virtual Environment & Dependencies

Create/activate the virtual environment and install pinned packages:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## 2. Database Setup (Docker PostgreSQL)

1. Copy `.env.example` to `.env` (or edit the existing `.env` with your credentials):

```bash
cp .env.example .env
```

2. Start PostgreSQL (and PGAdmin) with Docker:

```bash
docker compose up -d
```

- PostgreSQL runs on `localhost:5432`
- PGAdmin is available at `http://localhost:5050` (credentials from `.env`)

---

## 3. Apply Migrations

With the virtual environment active and PostgreSQL running:

```bash
python manage.py makemigrations
python manage.py migrate
```

Verify in PGAdmin that `api_company`, `api_kbentry`, and `api_querylog` tables exist.

---

## 4. Seed Knowledge Base Entries

Populate the knowledge base with curated technical Q&A entries across all categories (`api`, `database`, `cloud`, `framework`, `general`):

```bash
python manage.py seed_kb
```

This command is idempotent and can be safely re-run.

---

## 5. Run the Development Server

```bash
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/`.

---

## 6. API Endpoints

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register/` | Public | Register a company user, auto-create `Company` + `api_key`, return JWT |
| `POST` | `/api/auth/login/` | Public | Authenticate and return fresh JWT, `company_name`, `api_key` |
| `POST` | `/api/kb/query/` | JWT (`IsAuthenticated`) | Case-insensitive `Q` search on `KBEntry` + atomic `QueryLog` |
| `GET` | `/api/admin/usage-summary/` | JWT (`IsAdminUser`) | Platform-wide usage metrics (`total_queries`, `active_companies`, `top_search_terms`) |

### Testing the Admin Endpoint

Registered companies always default to `role = 'client'`. To test `GET /api/admin/usage-summary/`:

1. Update a company's `role` to `'admin'` in PGAdmin (`api_company` table) or via Django shell:
   ```bash
   python manage.py shell -c "from api.models import Company; c = Company.objects.first(); c.role = Company.Role.ADMIN; c.save()"
   ```
2. Call `POST /api/auth/login/` for that user to obtain a token.
3. Send `GET /api/admin/usage-summary/` with `Authorization: Bearer <token>`.

---

## 7. Running Automated Tests & Postman Collection

Run the Django test suite (using SQLite if Docker is not running, or against PostgreSQL):

```bash
USE_SQLITE=True python manage.py test
```

Import `TeamBoard_API.postman_collection.json` into Postman to run all 11 test scenarios interactively.
