# ExpenseIQ — Smart Expense Tracker

A Flask-based personal expense tracking web application with user authentication, category-wise monthly budgets, interactive Chart.js analytics, smart spending insights, monthly statistical reports, and CSV export.

---

## Tech Stack

- **Backend:** Python, Flask 3.0, Flask-Login, Flask-SQLAlchemy, SQLAlchemy 2.0, Werkzeug
- **Database:** SQLite (`instance/expense_tracker.db`, created automatically on startup)
- **Frontend:** HTML (Jinja2), CSS, vanilla JavaScript, Chart.js 4, Font Awesome, Google Fonts (Inter)

---

## How to Use This Project

### 1. Prerequisites
- Python 3.11 or newer installed on your system
- `pip` (included with Python)

### 2. Installation & Setup

Open a terminal inside the `Smart Expense Tracker` project folder:

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

### 3. Run the Application

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe app.py
```

**macOS / Linux:**
```bash
./.venv/bin/python app.py
```

Then open your browser and go to:
- **Local:** `http://127.0.0.1:5000`
- **Local Network:** `http://<your-ip>:5000`

*(Optional)* Set a custom secret key before launching:
```powershell
$env:SECRET_KEY = "your-strong-random-secret"
```

### 4. Step-by-Step Usage Guide

1. **Create an Account / Log In**
   - Go to `/register` to create an account (username, email, password of at least 6 characters).
   - 10 default categories are created automatically: *Food & Dining, Transportation, Entertainment, Healthcare, Shopping, Bills & Utilities, Education, Travel, Housing,* and *Other*.
   - Returning users can sign in at `/login` with optional "Remember me".

2. **Dashboard (`/`)**
   - View your monthly spending total (with month-over-month % change), total monthly budget, remaining budget, and today's spending.
   - Use the month/year dropdowns at the top to switch periods.
   - Check the **Daily Spending** bar chart, **By Category** doughnut chart, **Recent Transactions**, **Budget Snapshot**, and **Smart Insights**.

3. **Add, Edit, Filter & Export Expenses (`/expenses`)**
   - Click **New Expense** (`/expenses/add`) to log an expense with a title, amount, date, category (dropdown or quick-select buttons), and optional notes.
   - Use the **Filter** bar to search by title or filter by category, month, and year.
   - Click the pencil icon to edit an expense or the trash icon to delete it (with a confirmation modal).
   - Click **Export CSV** to download your filtered expenses as a `.csv` file.

4. **Set & Track Budgets (`/budgets`)**
   - Choose a month and year, then use **Set New Budget** to assign a spending limit to a category.
   - Track progress bars colored by status: green (under 80%), amber (80–99%), and red (over budget).
   - Click the pencil icon on any category card to update its budget, or set it to `0` to remove it.

5. **Analyze Spending (`/analytics`)**
   - Switch years to view the **Monthly Spending** bar chart.
   - Explore the **Weekly Spending Trend** line chart across `4W`, `8W`, `12W`, `6M`, and `1Y` ranges with back/forward navigation.
   - Review the **Category Breakdown** doughnut chart, **Budget vs. Actual** comparison (with its own month/year selector), and **Category Summary** table.

6. **Monthly Report (`/report`)**
   - Pick any month and year to generate a statistical summary: total spent, transaction count, mean, median, standard deviation, average daily spend, peak spending day, biggest expense, top category, and a 4-month trend chart.
   - Review **Anomaly Detection** for expenses more than 2 standard deviations above the monthly mean (`z > 2.0`), and check the **Month-End Forecast**.
   - Click **Export CSV** to download that month's expenses.

7. **Reset Data & Log Out**
   - Use the trash icon in the sidebar footer and type `RESET` to permanently clear all your expenses and budgets (categories remain).
   - Use the logout icon to end your session.

---

## Uses

- **Personal expense management:** Log and categorize everyday purchases to see where money goes.
- **Monthly budgeting:** Set category spending limits and monitor progress before overspending.
- **Habit analysis & reporting:** Identify top spending categories, unusual one-off expenses, and week-by-week or month-by-month trends.
- **Record keeping & backups:** Export filtered or monthly expenses to CSV for spreadsheets, tax prep, or personal archives.
- **Learning / portfolio project:** Demonstrates full-stack Flask development with blueprints, SQLAlchemy ORM, session authentication, REST API endpoints, Jinja2 templating, and Chart.js visualizations.

---

## Advantages

- **Simple & lightweight:** Minimal dependencies (`requirements.txt`), no external database server required—runs out of the box with SQLite.
- **Multi-user isolation:** Separate accounts with password hashing (`Werkzeug`) ensure each user only accesses their own expenses, budgets, and categories.
- **Rich visual analytics:** Clean, responsive UI (sidebar on desktop, bottom navigation on mobile) with multiple interactive Chart.js views.
- **Built-in insights & forecasting:** Automatically surfaces month-over-month changes, 80% / over-budget warnings, top categories, mean/median/std-dev stats, z-score outlier flags, and projected month-end spend.
- **Practical CSV export:** Export either all expenses matching your active filters or a specific month's report directly from the UI.
- **Modular codebase:** Cleanly separated into `app/models.py`, `app/helpers.py`, `app/routes/` (`auth`, `main`, `api`), `templates/`, and `static/`.

---

## Disadvantages

- **Expenses only (no income or savings tracking):** Cannot record income, net balance, savings goals, or savings rate.
- **Manual entry only:** No recurring/scheduled transactions, bank statement CSV import, or receipt OCR scanning.
- **Fixed categories:** Default categories are created on signup, but there is no UI or route to add, edit, or delete custom categories.
- **Basic analytics & forecasting:** Forecasting uses a simple linear daily average (and `/api/forecast`'s confidence bounds aren't shown in the UI), while z-score anomaly detection operates globally across all categories—so large fixed costs like rent may be repeatedly flagged as anomalies.
- **Currency & UI limitations:** Currency is hardcoded to `₹` across most of the app with no multi-currency setting, and a few labels in the Budgets and Add Expense pages still show `$`.
- **Single-file SQLite database:** Suitable for personal use and demos, but less ideal for heavy concurrent multi-user production deployments (and no database migrations setup such as Flask-Migrate).
- **Development-grade security defaults:** Lacks CSRF token protection on POST forms, password reset/email verification, rate limiting, and relies on a hardcoded fallback `SECRET_KEY` if the environment variable is not set; `app.py` also launches with `debug=True`.
- **Online asset dependency & limited filtering:** Fonts, Font Awesome icons, and Chart.js load from CDNs (offline use degrades styling/charts). Search matches expense titles only (not notes or amount ranges), and there are no automated tests yet.

---

## Project Structure

```text
Smart Expense Tracker/
├── app.py                  # Application entry point
├── requirements.txt        # Python dependencies
├── instance/
│   └── expense_tracker.db  # SQLite database (auto-created)
├── app/
│   ├── __init__.py         # App factory & extension initialization
│   ├── models.py           # User, Category, Expense, Budget models
│   ├── helpers.py          # Defaults, budget status, insights & report logic
│   └── routes/
│       ├── auth.py         # Register, login, logout, reset data
│       ├── main.py         # Page routes & CSV export
│       └── api.py          # JSON API endpoints for charts & forecast
├── templates/              # Jinja2 HTML templates
└── static/
    ├── css/style.css       # Application styles
    └── js/main.js          # UI interactions & Chart.js setup
```
