"""Demo workspace: one account, eight companies and forty realistic sales.

The amounts are the same figures shown in the application screenshots, so a
fresh database reproduces every KPI exactly:

    total sales   8,53,671.00   40 transactions
    premium (>5000)  23        8,06,980.00 revenue   57.5%
    normal            17           46,691.00
    average       21,341.78     highest 1,14,900.00   lowest 450.00
"""
from models.transaction import create_transaction, get_or_create_category
from models.company import get_or_create_company
from models.user import User
from models.db import get_db

DEMO_USERNAME = "demo"
DEMO_PASSWORD = "demo1234"

COMPANIES = [
    ("Apple", "Electronics", "sales@apple.com"),
    ("Tesla", "Automotive", "orders@tesla.com"),
    ("Microsoft", "Software", "business@microsoft.com"),
    ("Google", "Cloud", "cloud@google.com"),
    ("Meta", "Electronics", "hello@meta.com"),
    ("Amazon", "Electronics", "marketplace@amazon.com"),
    ("Flipkart", "Fashion", "support@flipkart.com"),
    ("Starbucks", "Food & Beverage", "stores@starbucks.com"),
]

# ref, product, company, date, amount, category, status
TRANSACTIONS = [
    ("TXN-0001", "Wireless Headphones", "Amazon", "2026-12-10", 2499, "Electronics", "Paid"),
    ("TXN-0002", "4K Smart TV", "Amazon", "2026-11-24", 42999, "Electronics", "Paid"),
    ("TXN-0003", "Echo Dot", "Amazon", "2026-11-02", 3499, "Electronics", "Pending"),
    ("TXN-0004", "Kindle Paperwhite", "Amazon", "2026-09-27", 14999, "Electronics", "Paid"),
    ("TXN-0005", "Ergonomic Office Chair", "Amazon", "2026-08-12", 8999, "Services", "Paid"),
    ("TXN-0006", "Running Shoes", "Flipkart", "2026-12-13", 2999, "Fashion", "Paid"),
    ("TXN-0007", "Gift Card", "Starbucks", "2026-12-02", 1000, "Services", "Paid"),
    ("TXN-0008", "Smart Watch", "Flipkart", "2026-11-09", 8990, "Electronics", "Pending"),
    ("TXN-0009", "Bluetooth Speaker", "Flipkart", "2026-11-29", 1999, "Electronics", "Paid"),
    ("TXN-0010", "Cold Brew", "Starbucks", "2026-11-15", 450, "Food & Beverage", "Paid"),
    ("TXN-0011", "Coffee Beans", "Starbucks", "2026-12-15", 850, "Food & Beverage", "Paid"),
    ("TXN-0012", "Merchandise Mug", "Starbucks", "2026-10-20", 1200, "Fashion", "Pending"),
    ("TXN-0013", "Laptop Backpack", "Flipkart", "2026-10-08", 2499, "Fashion", "Paid"),
    ("TXN-0014", "Xbox Gift Card", "Microsoft", "2026-10-03", 3000, "Software", "Paid"),
    ("TXN-0015", "Team Catering", "Starbucks", "2026-09-04", 7500, "Services", "Paid"),
    ("TXN-0016", "Meta Quest 3", "Meta", "2026-12-07", 29999, "Electronics", "Paid"),
    ("TXN-0017", "Portal Display", "Meta", "2026-11-20", 19999, "Electronics", "Paid"),
    ("TXN-0018", "Ray-Ban Stories", "Meta", "2026-10-25", 19999, "Fashion", "Pending"),
    ("TXN-0019", "Workspace Subscription", "Google", "2026-09-25", 1200, "Software", "Paid"),
    ("TXN-0020", "Developer Conference", "Meta", "2026-09-18", 5000, "Services", "Paid"),
    ("TXN-0021", "Wall Connector", "Tesla", "2026-12-11", 12500, "Automotive", "Paid"),
    ("TXN-0022", "Mobile Connector", "Tesla", "2026-11-26", 6500, "Automotive", "Paid"),
    ("TXN-0023", "Coffee Maker", "Flipkart", "2026-08-24", 4999, "Food & Beverage", "Paid"),
    ("TXN-0024", "Model Y Service", "Tesla", "2026-09-21", 15000, "Automotive", "Paid"),
    ("TXN-0025", "Cybertruck Deposit", "Tesla", "2026-07-29", 100000, "Automotive", "Paid"),
    ("TXN-0026", "Microsoft 365", "Microsoft", "2026-12-14", 6999, "Software", "Paid"),
    ("TXN-0027", "Azure Credit", "Microsoft", "2026-11-23", 25000, "Cloud", "Paid"),
    ("TXN-0028", "Surface Laptop", "Microsoft", "2026-10-31", 92999, "Electronics", "Pending"),
    ("TXN-0029", "Copilot Subscription", "Microsoft", "2026-08-19", 2999, "Software", "Paid"),
    ("TXN-0030", "Chromecast", "Google", "2026-08-08", 4999, "Electronics", "Paid"),
    ("TXN-0031", "iPhone 15", "Apple", "2026-12-12", 79900, "Electronics", "Paid"),
    ("TXN-0032", "MacBook Air", "Apple", "2026-11-27", 114900, "Electronics", "Paid"),
    ("TXN-0033", "AirPods Pro", "Apple", "2026-11-11", 24900, "Electronics", "Paid"),
    ("TXN-0034", "Apple Watch", "Apple", "2026-10-11", 41900, "Electronics", "Pending"),
    ("TXN-0035", "iPad", "Apple", "2026-08-28", 34900, "Electronics", "Paid"),
    ("TXN-0036", "Google Cloud Credit", "Google", "2026-12-09", 18000, "Cloud", "Paid"),
    ("TXN-0037", "Pixel 8", "Google", "2026-11-21", 69999, "Electronics", "Paid"),
    ("TXN-0038", "Nest Hub", "Google", "2026-10-28", 9999, "Electronics", "Paid"),
    ("TXN-0039", "VR Accessories", "Meta", "2026-08-03", 3499, "Electronics", "Paid"),
    ("TXN-0040", "Supercharger Credit", "Tesla", "2026-11-05", 4000, "Services", "Pending"),
]


def seed_initial_data():
    """Create the demo account once; safe to call on every application start."""
    db = get_db()
    existing = db.execute(
        "SELECT id FROM users WHERE username = ?", (DEMO_USERNAME,)
    ).fetchone()
    if existing:
        return False

    user = User.create(
        full_name="Demo Analyst",
        email="demo@example.com",
        username=DEMO_USERNAME,
        password=DEMO_PASSWORD,
    )

    companies = {}
    for name, category, contact in COMPANIES:
        company = get_or_create_company(user.id, name, category, contact)
        companies[name] = company["id"]

    for ref, product, company_name, day, amount, category, status in TRANSACTIONS:
        category_id = get_or_create_category(category)
        create_transaction(
            user_id=user.id,
            company_id=companies[company_name],
            transaction_ref=ref,
            product_name=product,
            transaction_date=day,
            sales_amount=amount,
            category_id=category_id,
            payment_status=status,
        )
    return True
