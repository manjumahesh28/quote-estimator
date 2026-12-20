# Quote Estimator

A web app for an architecture firm. It estimates the cost of a **new project** by finding the
**closest past quotations**, adjusting their rates to today's prices, the new project's quality
level and its location, and producing a **Bill of Quantities (BOQ)** in the firm's order.

- **Backend:** Django 6 + Django REST Framework (Python)
- **Frontend:** React 18 + Vite
- **Hosting:** Vercel (React build + Django API as a Python function, same domain)
- **Database:** Postgres on Neon (added from the Vercel Marketplace)

---

## 1. How it works

**Similarity (0–100%)** compares each past quotation on six attributes:

| Attribute | Weight | How it is scored |
|---|---|---|
| Building type | 35% | Same type = 1, same family (e.g. villa ↔ residential tower) = 0.5, else 0 |
| Area | 25% | Log scale; 4× bigger or smaller → 0 |
| Quality tier | 20% | Economy / Standard / Premium / Luxury; each step apart −⅓ |
| Floors | 8% | Log scale; 10× difference → 0 |
| Location | 7% | Same emirate = 1, different = 0.5 |
| Recency | 5% | Loses 10% per year of age |

**Closest K** (default 3, at least 40% similar) are used. Each match's rate is adjusted:

```
adjusted rate = past cost/m² × (1.04)^(years since quote)
              × tier multiplier(new) / tier multiplier(past)
              × location factor(new) / location factor(past)
```

**Estimate** = weighted average of the adjusted rates × new area, where weight = similarity².
**Range** comes from how much the matches disagree (at least ±5%, wider for weak matches).
**Confidence** is high, medium or low. **VAT** is 5%, shown separately.

**BOQ.** Each item's share of cost is averaged across the matches. Its quantity is the matches'
average quantity per m² × the new area. Items with no quantity are lump sums ("LS"). Categories
always appear in the firm's order:

1. Design & Consultancy Fees
2. Preliminaries
3. Substructure & Foundations
4. Superstructure
5. Facade & Envelope
6. MEP Services
7. Internal Finishes
8. External Works
9. Other (only if the matches have it)

The engine is in `backend/quotes/engine.py`.

---

## 2. Project layout

```
quote-estimator/
├── api/index.py            Vercel entry point (exposes the Django app)
├── vercel.json             build, output folder and routing for Vercel
├── requirements.txt        Python packages (Vercel installs these)
├── .python-version         Python 3.12
├── backend/
│   ├── manage.py
│   ├── config/             settings, URLs, WSGI
│   └── quotes/
│       ├── engine.py       the estimating engine (pure Python)
│       ├── models.py       PastQuotation, QuotationItem, Estimate
│       ├── importer.py     CSV import of past quotations
│       ├── views.py        REST API
│       ├── serializers.py
│       ├── admin.py
│       ├── tests.py        10 tests (engine, import, API)
│       ├── management/commands/seed_quotations.py
│       └── sample_data/    make_sample_csv.py + sample_quotations.csv (45 quotations)
└── frontend/
    ├── package.json, package-lock.json, vite.config.js, index.html
    └── src/                App.jsx, api.js, index.css, main.jsx
```

---

## 3. Run it locally

You need Python 3.12+ and Node 18+. On Windows PowerShell:

```powershell
# Backend (first terminal), from the project root
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cd backend
python manage.py migrate
python manage.py seed_quotations          # loads the 45 sample quotations
python manage.py test quotes              # 10 tests
python manage.py runserver                # http://127.0.0.1:8000

# Frontend (second terminal), from the project root
cd frontend
npm install
npm run dev                               # http://localhost:5173
```

Open **http://localhost:5173**. Locally the database is `backend/db.sqlite3`.
Optional admin login: `python manage.py createsuperuser`, then `/admin/`.

---

## 4. Deploy to Vercel

### 4.1 Put the code on GitHub
From the project root (the folder that contains `vercel.json`):

```powershell
git init
git add .
git commit -m "Quote estimator"
git branch -M main
git remote add origin https://github.com/manjumahesh28/quote-estimator.git
git push -u origin main
```

Create the empty repository `quote-estimator` on GitHub first (no README, no .gitignore).

### 4.2 Create the project on Vercel
1. Go to **vercel.com → Add New… → Project** and import the `quote-estimator` repository.
2. Leave the settings as they are. Vercel reads `vercel.json` for the build command and the output folder. Framework preset: **Other**. Root directory: the repository root.
3. Before clicking Deploy, add the database (4.3) and the secret key (4.4). Or deploy now and add them after. Either way works.

### 4.3 Add the database (Neon Postgres)
1. In the project, open **Storage** (or Marketplace) → **Neon** → create a database, and connect it to this project.
   This adds a `DATABASE_URL` environment variable automatically.
2. Vercel's Hobby plan includes a Neon free tier. Check the current limits for your plan.

### 4.4 Add the secret key
Generate one locally:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```
In the project, **Settings → Environment Variables**, add:

| Name | Value |
|---|---|
| `DJANGO_SECRET_KEY` | the generated value |

`DJANGO_DEBUG` defaults to off on Vercel, and `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` already
allow `*.vercel.app`. If you attach a custom domain, add it to `DJANGO_ALLOWED_HOSTS` and
`CSRF_TRUSTED_ORIGINS` (for example `https://estimator.yourfirm.ae`).

Then click **Deployments → Redeploy** so the new variables take effect.

### 4.5 Create the tables and load the sample data (once)
Vercel does not run migrations for you. Run these once from your PC, using the database URL from
Neon (Neon dashboard → Connection details, or Vercel → Settings → Environment Variables):

```powershell
.venv\Scripts\activate
cd backend
$env:DATABASE_URL = "postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require"
python manage.py migrate
python manage.py seed_quotations --if-needed
python manage.py createsuperuser          # optional, for /admin/
```

Your live site is then `https://<project>.vercel.app`. Each push to `main` redeploys automatically.

### 4.6 Loading the firm's real quotations
Use the **Past quotations → Upload CSV** tab, or the admin site. Use the same columns as the sample
file (`backend/quotes/sample_data/sample_quotations.csv`):

- **Required:** `reference, project_name, building_type, location, area_sqm, floors, quality_tier (1–4), quote_year, category, amount`
- **Optional:** `client, notes, total_cost, item, description, unit, quantity, rate`
- **One row per BOQ line**, grouped by `reference`. An existing reference is updated.
- **Building types:** `villa, residential_tower, office, retail, warehouse, school, hospital, hotel, interior_fitout`
- **Categories:** `fees, prelims, substructure, structure, envelope, mep, finishes, external, other`

A quotation with a bad row is skipped as a whole, and the reason is shown after the upload.

---

## 5. API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/estimate/` | Estimate a new project (`save: true` stores it) |
| GET | `/api/meta/` | Dropdown options and the engine settings |
| GET / POST | `/api/quotations/` | List / add past quotations (with BOQ lines) |
| GET / PUT / DELETE | `/api/quotations/{id}/` | View, edit or delete one |
| POST | `/api/quotations/upload/` | Bulk import a CSV (form field `file`) |
| GET | `/api/estimates/` | Saved estimates |
| GET | `/healthz` | Health check |
| — | `/admin/` | Django admin |

Example (PowerShell):
```powershell
Invoke-RestMethod -Method Post -Uri https://<project>.vercel.app/api/estimate/ `
  -ContentType "application/json" `
  -Body '{"project_name":"Al Barsha Villa","building_type":"villa","location":"Dubai","area_sqm":650,"floors":2,"quality_tier":3}'
```

---

## 6. Things to know

- **No login yet.** Anyone who has the link can view, add, upload and delete quotations. Before
  real client data goes in, add authentication (for example Django login for staff, with the
  write endpoints restricted to staff).
- **Sample data is invented.** Escalation (4%/yr), tier multipliers and location factors are
  starting values. They should be calibrated from the firm's own history.
- **The database must be set.** Without `DATABASE_URL`, Vercel uses a temporary SQLite file that is
  wiped whenever the function restarts. Set the Neon database before using the site.
- **Serverless limits.** Each request has a time limit (30 seconds in `vercel.json`). Estimates
  take well under a second, so this is only a concern for very large uploads.
- **Old Google Cloud setup.** The Cloud Run service, Cloud SQL instance and Cloud Build pipeline
  from the earlier version are no longer used. Delete them to stop any charges:
  `gcloud run services delete estimator --region me-central1` and
  `gcloud sql instances delete estimator-db`.
