# High-Value Sales Aggregator

A complete Flask + SQLite business-intelligence project for a B.Tech CSE / AI-ML college demonstration. It aggregates company sales, extracts premium transactions with **Python list comprehensions**, and provides interactive analytics and downloadable reports.

## Quick start

```bash
cd high_value_sales_aggregator
python -m pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000` (or the live preview URL supplied by your environment). The server binds to `0.0.0.0` for container/preview compatibility.

### Demo account

- **Username:** `demo`
- **Password:** `demo1234`

The first run creates a demo account with 8 companies and 40 realistic transactions. You can also register a new account; sample data is loaded by default so the dashboard is immediately demonstrable.

> The demo credentials and default secret key are for local academic use only. Set a strong `SECRET_KEY` before deploying.

## Features

- Secure registration/login with Werkzeug password hashing, Flask-Login sessions, remember-me, logout, protected routes, and CSRF-protected POST forms.
- User-specific SQLite tables for users, companies, transactions, and categories.
- Full transaction CRUD, search, company/date/amount filters, sorting, detail views, and a filter-aware monthly sales graph.
- Company CRUD with transaction totals and company-filtered dashboards.
- Dashboard KPIs: total sales, transaction count, premium count/revenue, average, highest, lowest, and premium percentage.
- Live threshold control backed by `/api/premium`; the Python list comprehension engine runs on the server.
- Monthly, weekly, daily, company, category, premium-vs-normal, growth, and top-10 analytics using a locally bundled Chart.js.
- CSV and XLSX imports with row-level validation, duplicate detection, missing-value defaults, and new-company creation.
- CSV transaction export, premium-sales CSV, formatted Excel report, and ReportLab PDF report.
- Responsive dark glassmorphism interface with no external frontend dependency.
- Shared feature sidebar for authenticated workspaces and an **Explore features** drawer for public/mobile visitors; protected links return to the requested feature after login.
- Academic project guide at `/documentation` and detailed documentation in `docs/`.

## Project structure

```text
High_Value_Sales_Aggregator/
├── app.py                 # Application factory and app entry point
├── config.py              # Environment-aware configuration
├── requirements.txt
├── database/database.db   # Created automatically; persistent SQLite data
├── models/                # User, company, transaction, and SQLite helpers
├── routes/                # Auth, dashboard, sales, analytics, reports blueprints
├── services/              # List comprehensions, analytics, imports/exports, seed data
├── templates/             # Server-rendered HTML views
├── static/                # Local CSS, JavaScript, and Chart.js bundle
├── docs/                  # Academic report and demonstration guide
└── tests/                 # Pytest unit and integration tests
```

## The academic list-comprehension engine

The central rule is deliberately small and readable (`services/sales_processor.py`):

```python
transactions = [500, 1200, 5000, 8000, 15000, 25000]
threshold = 5000
premium_sales = [amount for amount in transactions if amount > threshold]
# [8000, 15000, 25000]
```

For database records, the same rule is applied to dictionaries:

```python
premium = [
    transaction for transaction in transactions
    if float(transaction["sales_amount"]) > threshold
]
normal = [
    transaction for transaction in transactions
    if float(transaction["sales_amount"]) <= threshold
]
```

The comparison is strictly `>`: a transaction exactly equal to the threshold is normal. Empty lists return safe zero-value statistics. Dashboard, analytics, and report pages all call these shared functions, so their results stay consistent.

## Import format

Download the template from **Transactions → Import → Download CSV template**. Recognized headers include:

```text
transaction_ref, company_name, product_name, transaction_date, sales_amount, category, payment_status
```

Dates can be ISO (`2026-12-18`) or common `DD-MM-YYYY` / `DD/MM/YYYY` formats. Amounts may contain currency symbols or commas. Missing category defaults to `General`; missing payment status defaults to `Paid`. Invalid rows are reported and skipped. Duplicate `(user_id, transaction_ref)` records are skipped rather than overwriting existing data.

## Reports

Open **Reports**, choose optional company/date filters and a premium threshold, then download:

- **Excel report** (`.xlsx`) with a styled transaction sheet and KPI summary sheet.
- **PDF report** (`.pdf`) with summary cards and a premium transaction table.
- **Premium CSV** (`.csv`) containing only transactions above the threshold.

Amounts are presented in INR (`₹`) in the web UI and as INR in generated documents.

## Tests

```bash
python -m pip install pytest
pytest
```

The 16-test suite covers strict premium filtering, empty datasets, public pages, login protection, the feature navigator and safe post-login redirects, the filter-aware transaction graph, CRUD, user isolation, CSRF protection, CSV validation/import, and Excel/PDF/CSV downloads.

## Academic documentation

See [`docs/PROJECT_REPORT.md`](docs/PROJECT_REPORT.md) for the full college report outline and [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) for a viva demonstration. The in-app guide is available at `/documentation`.

## Configuration

Environment variables:

- `SECRET_KEY`: replace the local development secret in production.
- `DATABASE_PATH`: override the SQLite file location.
- `SEED_DEMO_DATA=false`: disable automatic demo-account creation on a fresh database.
- `PORT`: override the default port `5000`.

SQLite is intentionally used instead of a heavy ORM to keep the project approachable for beginners. CSRF protection is enabled for state-changing forms. For a multi-user production deployment, also configure HTTPS, SMTP-backed recovery, login rate limiting, and a production-grade database.
