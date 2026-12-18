# Viva / College Demonstration Script

## 1. Opening (30 seconds)

“This is the High-Value Sales Aggregator, a Flask and SQLite business-intelligence project. Its academic core is a Python list comprehension that identifies premium sales using a user-defined threshold.”

Open the landing page and then log in with `demo` / `demo1234`.

## 2. Dashboard (2 minutes)

1. Point to the eight KPI cards and explain that they are calculated from database records.
2. Change the premium threshold in **Premium finder**.
3. Show the live premium count, revenue, and transaction list updating through `/api/premium`.
4. Display the code panel and explain the strict `>` comparison.
5. Open **Recent transactions** and **Company pulse**.

## 3. Sales management (2 minutes)

1. Open **Transactions** and apply a company or amount filter.
2. Add a transaction with a unique ID.
3. Return to the dashboard and observe the changed totals.
4. Edit or delete the transaction and show the database-backed update.
5. Open **Companies** and compare company totals.

## 4. Import and exports (2 minutes)

1. Open **Import data** and download the CSV template.
2. Upload a small CSV containing one valid row and one invalid row.
3. Show the successful import and row-level validation message.
4. Open **Reports** and download Excel, PDF, and premium CSV files.

## 5. Analytics and academic explanation (2 minutes)

1. Open **Analytics** and explain monthly, weekly, company, category, and trend charts.
2. Apply a date/company filter and show that all charts use the filtered list.
3. Open `/documentation` and explain the architecture and ER diagram.
4. Run `pytest` to show automated tests for filtering, authentication, CRUD, and exports.

## Suggested questions

- Why is the threshold comparison strict?
- How does the application prevent one user from reading another user’s records?
- What happens when an import contains a duplicate transaction ID?
- How do SQLite foreign keys maintain consistency when a company is deleted?
- Why are empty datasets handled with zero defaults?
