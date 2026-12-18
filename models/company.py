"""Company CRUD operations, always scoped to the logged-in user."""
from models.db import get_db


def get_companies(user_id):
    rows = get_db().execute(
        """SELECT c.*,
                  COUNT(t.id) AS transaction_count,
                  COALESCE(SUM(t.sales_amount), 0) AS total_sales
           FROM companies c
           LEFT JOIN transactions t ON t.company_id = c.id AND t.user_id = c.user_id
           WHERE c.user_id = ?
           GROUP BY c.id
           ORDER BY c.name""",
        (user_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_company(user_id, company_id):
    row = get_db().execute(
        "SELECT * FROM companies WHERE id = ? AND user_id = ?",
        (company_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def get_or_create_company(user_id, name, category="Custom Company", contact=""):
    """Return a company, creating it when an import introduces a new name."""
    name = (name or "").strip()
    if not name:
        raise ValueError("Company name is required.")
    existing = get_db().execute(
        "SELECT * FROM companies WHERE user_id = ? AND name = ? COLLATE NOCASE",
        (user_id, name),
    ).fetchone()
    if existing:
        return dict(existing)
    db = get_db()
    cursor = db.execute(
        "INSERT INTO companies(user_id, name, category, contact) VALUES (?, ?, ?, ?)",
        (user_id, name, (category or "Custom Company").strip(), (contact or "").strip()),
    )
    db.commit()
    return get_company(user_id, cursor.lastrowid)


def create_company(user_id, name, category, contact=""):
    return get_or_create_company(user_id, name, category, contact)


def update_company(user_id, company_id, name, category, contact=""):
    name = (name or "").strip()
    if not name:
        raise ValueError("Company name is required.")
    db = get_db()
    db.execute(
        """UPDATE companies SET name = ?, category = ?, contact = ?
           WHERE id = ? AND user_id = ?""",
        (name, (category or "Custom Company").strip(), (contact or "").strip(), company_id, user_id),
    )
    db.commit()
    return get_company(user_id, company_id)


def delete_company(user_id, company_id):
    """Delete a company and its dependent transactions (foreign key cascade)."""
    db = get_db()
    cursor = db.execute(
        "DELETE FROM companies WHERE id = ? AND user_id = ?", (company_id, user_id)
    )
    db.commit()
    return cursor.rowcount > 0
