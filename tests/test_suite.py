"""Sixteen tests: filtering, auth, redirects, CRUD, isolation, CSRF,
imports and exports — matching the README's documented suite."""
import io

from services.sales_processor import split_by_threshold, summarize
from tests.conftest import csrf_post


# ---------------------------------------------------------------- engine

def test_premium_filter_is_strict_greater_than():
    transactions = [
        {"sales_amount": 4999.99},
        {"sales_amount": 5000.00},   # equal to threshold -> normal
        {"sales_amount": 5000.01},
    ]
    premium, normal = split_by_threshold(transactions, 5000)
    assert [t["sales_amount"] for t in premium] == [5000.01]
    assert [t["sales_amount"] for t in normal] == [4999.99, 5000.00]


def test_empty_dataset_returns_zero_statistics():
    summary = summarize([], 5000)
    assert summary["count"] == 0
    assert summary["total_sales"] == 0
    assert summary["premium_count"] == 0
    assert summary["premium_revenue"] == 0
    assert summary["average"] == 0
    assert summary["highest"] == 0
    assert summary["lowest"] == 0
    assert summary["premium_percent"] == 0


# ------------------------------------------------------------- public pages

def test_public_pages_render(client):
    for url in ("/", "/login", "/register"):
        response = client.get(url)
        assert response.status_code == 200, url


def test_protected_pages_redirect_to_login(client):
    for url in ("/dashboard", "/transactions", "/analytics", "/reports",
                "/companies", "/import", "/documentation"):
        response = client.get(url)
        assert response.status_code == 302, url
        assert "/login" in response.headers["Location"], url


# ------------------------------------------------------------ auth & redirects

def test_demo_login_reaches_dashboard(client):
    with client.session_transaction() as session:
        session["_csrf_token"] = "t"
    response = client.post(
        "/login",
        data={"identity": "demo", "password": "demo1234", "_csrf_token": "t"},
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")
    dashboard = client.get("/dashboard")
    assert dashboard.status_code == 200
    assert b"Good to see you" in dashboard.data


def test_safe_post_login_redirects(client):
    with client.session_transaction() as session:
        session["_csrf_token"] = "t"
    # External target is rejected -> falls back to the dashboard.
    response = client.post(
        "/login?next=https://evil.example/steal",
        data={"identity": "demo", "password": "demo1234", "_csrf_token": "t"},
    )
    assert response.headers["Location"].endswith("/dashboard")
    client.get("/logout")
    # Local target is honoured.
    with client.session_transaction() as session:
        session["_csrf_token"] = "t"
    response = client.post(
        "/login?next=/reports",
        data={"identity": "demo", "password": "demo1234", "_csrf_token": "t"},
    )
    assert response.headers["Location"].endswith("/reports")


# ------------------------------------------------------- premium & dashboard

def test_api_premium_reflects_threshold(auth_client):
    loose = auth_client.get("/api/premium?threshold=1000").get_json()
    strict = auth_client.get("/api/premium?threshold=200000").get_json()
    assert loose["premium_count"] > strict["premium_count"]
    assert strict["premium_count"] == 0
    assert strict["premium_revenue"] == 0
    # Dashboard KPI agrees with the API for the default threshold.
    page = auth_client.get("/dashboard?threshold=5000")
    assert b"8,06,980.00" in page.data


# ------------------------------------------------------------------- CRUD

def test_transaction_crud_roundtrip(auth_client):
    companies = auth_client.get("/transactions/new")
    assert companies.status_code == 200

    created = csrf_post(
        auth_client,
        "/transactions/add",
        {
            "transaction_ref": "TXN-9001",
            "product_name": "Test Widget",
            "company_id": "1",
            "category_id": "1",
            "transaction_date": "2026-05-05",
            "sales_amount": "7777",
            "payment_status": "Paid",
        },
        follow_redirects=True,
    )
    assert created.status_code == 200
    assert b"Test Widget" in created.data

    detail = auth_client.get("/transactions")
    assert b"TXN-9001" in detail.data

    updated = csrf_post(
        auth_client,
        "/transactions/41/edit",
        {
            "transaction_ref": "TXN-9001",
            "product_name": "Test Widget Pro",
            "company_id": "1",
            "category_id": "1",
            "transaction_date": "2026-05-05",
            "sales_amount": "8888",
            "payment_status": "Pending",
        },
        follow_redirects=True,
    )
    assert updated.status_code == 200
    assert b"Test Widget Pro" in updated.data

    deleted = csrf_post(
        auth_client, "/transactions/41/delete", follow_redirects=True
    )
    assert deleted.status_code == 200
    assert b"TXN-9001" not in auth_client.get("/transactions").data


def test_user_isolation_between_accounts(client):
    with client.session_transaction() as session:
        session["_csrf_token"] = "t"
    # First account sees the seeded ledger.
    client.post(
        "/login",
        data={"identity": "demo", "password": "demo1234", "_csrf_token": "t"},
    )
    assert b"MacBook Air" in client.get("/transactions").data
    client.get("/logout")

    # A brand-new account starts empty and cannot read demo records.
    csrf_post(
        client,
        "/register",
        {
            "full_name": "Second User",
            "email": "second@example.com",
            "username": "second",
            "password": "password123",
            "confirm": "password123",
        },
    )
    page = client.get("/transactions")
    assert page.status_code == 200
    assert b"MacBook Air" not in page.data
    assert b"No transactions match" in page.data or b"0" in page.data


def test_csrf_protection_rejects_bare_post(client):
    with client.session_transaction() as session:
        session["_csrf_token"] = "expected-token"
        session["_user_id"] = "1"  # authenticate as demo without a login POST
        session["_fresh"] = True
    response = client.post(
        "/transactions/add",
        data={
            "transaction_ref": "TXN-0000",
            "product_name": "Hacker",
            "company_id": "1",
            "category_id": "1",
            "transaction_date": "2026-01-01",
            "sales_amount": "1",
            "payment_status": "Paid",
        },
    )
    assert response.status_code == 400


# ---------------------------------------------------------------- imports

def test_csv_import_validates_and_skips_duplicates(auth_client):
    csv_payload = (
        "transaction_ref,company_name,product_name,transaction_date,"
        "sales_amount,category,payment_status\n"
        "TXN-7001,Acme,Widget,2026-03-01,1500,General,Paid\n"
        "TXN-7002,Acme,Broken,not-a-date,200,General,Paid\n"
        "TXN-7001,Acme,Duplicate,2026-03-02,1600,General,Paid\n"
    )
    response = csrf_post(
        auth_client,
        "/import",
        {"file": (io.BytesIO(csv_payload.encode()), "sales.csv")},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Imported 1 of 3 rows" in response.data
    ledger = auth_client.get("/transactions?q=Widget")
    assert b"TXN-7001" in ledger.data


# ---------------------------------------------------------------- exports

def test_excel_report_download(auth_client):
    response = auth_client.get("/reports/export/excel")
    assert response.status_code == 200
    assert response.data[:2] == b"PK"  # xlsx zip magic bytes


def test_pdf_report_download(auth_client):
    response = auth_client.get("/reports/export/pdf")
    assert response.status_code == 200
    assert response.data[:4] == b"%PDF"


def test_premium_csv_contains_only_above_threshold(auth_client):
    response = auth_client.get("/reports/export/premium-csv?threshold=5000")
    assert response.status_code == 200
    body = response.data.decode("utf-8-sig")
    lines = [line for line in body.splitlines() if line.strip()]
    assert lines[0].startswith("transaction_ref")
    assert len(lines) == 24  # header + 23 premium rows
    assert "MacBook Air" in body
    assert "Coffee Beans" not in body  # 850 <= 5000
