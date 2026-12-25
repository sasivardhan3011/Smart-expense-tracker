import statistics as _stats
import calendar as _calendar
from datetime import date
from sqlalchemy import func, extract
from collections import defaultdict
from calendar import monthrange
from app import db
from app.models import Expense, Budget, Category


DEFAULT_CATEGORIES = [
    {'name': 'Food & Dining',     'icon': '🍕', 'color': '#f97316'},
    {'name': 'Transportation',    'icon': '🚗', 'color': '#3b82f6'},
    {'name': 'Entertainment',     'icon': '🎬', 'color': '#8b5cf6'},
    {'name': 'Healthcare',        'icon': '🏥', 'color': '#ef4444'},
    {'name': 'Shopping',          'icon': '🛍️', 'color': '#ec4899'},
    {'name': 'Bills & Utilities', 'icon': '💡', 'color': '#eab308'},
    {'name': 'Education',         'icon': '📚', 'color': '#14b8a6'},
    {'name': 'Travel',            'icon': '✈️', 'color': '#06b6d4'},
    {'name': 'Housing',           'icon': '🏠', 'color': '#22c55e'},
    {'name': 'Other',             'icon': '🎯', 'color': '#94a3b8'},
]


def create_default_categories(user_id):
    for cat in DEFAULT_CATEGORIES:
        db.session.add(Category(
            name=cat['name'], icon=cat['icon'],
            color=cat['color'], user_id=user_id,
        ))
    db.session.commit()


def get_monthly_expenses(user_id, month, year):
    return Expense.query.filter(
        Expense.user_id == user_id,
        extract('month', Expense.date) == month,
        extract('year', Expense.date) == year,
    ).all()


def get_budget_status(user_id, month, year):
    categories = Category.query.filter_by(user_id=user_id).all()
    status = []
    for cat in categories:
        budget = Budget.query.filter_by(
            user_id=user_id, category_id=cat.id, month=month, year=year
        ).first()
        spent = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == user_id,
            Expense.category_id == cat.id,
            extract('month', Expense.date) == month,
            extract('year', Expense.date) == year,
        ).scalar() or 0
        if budget or spent > 0:
            pct = min((spent / budget.amount * 100) if budget and budget.amount > 0 else 0, 100)
            status.append({
                'category': cat,
                'budget': budget.amount if budget else 0,
                'spent': round(spent, 2),
                'percentage': round(pct, 1),
                'over_budget': spent > budget.amount if budget and budget.amount > 0 else False,
            })
    return status


def generate_insights(user_id, month, year):
    insights = []
    current_expenses = get_monthly_expenses(user_id, month, year)
    current_total = sum(e.amount for e in current_expenses)

    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    prev_total = sum(e.amount for e in get_monthly_expenses(user_id, prev_month, prev_year))

    if prev_total > 0:
        change = ((current_total - prev_total) / prev_total) * 100
        if change > 5:
            insights.append({'type': 'warning', 'icon': '📈',
                'text': f'Spending is up {abs(change):.1f}% vs last month (₹{current_total:.2f} vs ₹{prev_total:.2f})'})
        elif change < -5:
            insights.append({'type': 'success', 'icon': '📉',
                'text': f'You spent {abs(change):.1f}% less than last month — great discipline!'})
        else:
            insights.append({'type': 'info', 'icon': '⚖️',
                'text': f'Spending is on par with last month (₹{current_total:.2f} vs ₹{prev_total:.2f})'})

    for bs in get_budget_status(user_id, month, year):
        if bs['over_budget']:
            insights.append({'type': 'danger', 'icon': '🚨',
                'text': f'Over budget in {bs["category"].name}! Spent ₹{bs["spent"]:.2f} of ₹{bs["budget"]:.2f}'})
        elif bs['budget'] > 0 and bs['percentage'] >= 80:
            insights.append({'type': 'warning', 'icon': '⚠️',
                'text': f'{bs["category"].name} is at {bs["percentage"]:.0f}% of budget (₹{bs["spent"]:.2f}/₹{bs["budget"]:.2f})'})

    if current_expenses:
        today = date.today()
        days_passed = today.day if today.year == year and today.month == month else monthrange(year, month)[1]
        avg_daily = current_total / days_passed if days_passed > 0 else 0
        insights.append({'type': 'info', 'icon': '📊',
            'text': f'Average daily spend this month: ₹{avg_daily:.2f}/day'})

        cat_totals = defaultdict(float)
        cat_names = {}
        for exp in current_expenses:
            cat_totals[exp.category_id] += exp.amount
            cat_names[exp.category_id] = f'{exp.category.icon} {exp.category.name}'
        if cat_totals:
            top = max(cat_totals, key=cat_totals.get)
            insights.append({'type': 'info', 'icon': '🏆',
                'text': f'Top spending category: {cat_names[top]} (₹{cat_totals[top]:.2f})'})

    return insights[:6]


def generate_report(user_id, month, year):
    """Comprehensive monthly financial report using Python statistics module."""
    expenses = get_monthly_expenses(user_id, month, year)
    if not expenses:
        return None

    amounts = [e.amount for e in expenses]
    days_in_month = monthrange(year, month)[1]
    today = date.today()

    days_elapsed = today.day if (today.year == year and today.month == month) else days_in_month
    days_remaining = max(days_in_month - days_elapsed, 0)

    total = round(sum(amounts), 2)
    count = len(amounts)
    avg_expense = round(_stats.mean(amounts), 2)
    median_expense = round(_stats.median(amounts), 2)
    std_dev = round(_stats.stdev(amounts), 2) if count > 1 else 0.0
    avg_daily = round(total / days_elapsed, 2) if days_elapsed > 0 else 0.0

    # Daily spending map
    daily = defaultdict(float)
    for e in expenses:
        daily[e.date.day] += e.amount
    max_day = max(daily, key=daily.get) if daily else None
    max_day_amount = round(daily[max_day], 2) if max_day else 0.0

    # Category breakdown
    cat_totals = defaultdict(float)
    cat_counts = defaultdict(int)
    for e in expenses:
        cat_totals[e.category.name] += e.amount
        cat_counts[e.category.name] += 1

    top_category_name = max(cat_totals, key=cat_totals.get) if cat_totals else None

    # Biggest single expense
    biggest = max(expenses, key=lambda e: e.amount) if expenses else None

    # Forecast to end of month (current spend + projected remaining days)
    forecast_total = round(total + avg_daily * days_remaining, 2) if days_remaining > 0 else total

    # Outlier detection using z-score (flag expenses > 2 std devs above mean)
    outliers = []
    if std_dev > 0:
        for e in expenses:
            z = (e.amount - avg_expense) / std_dev
            if z > 2.0:
                outliers.append({'expense': e, 'z_score': round(z, 2)})
        outliers.sort(key=lambda x: x['z_score'], reverse=True)

    # Previous 3 months for trend comparison
    monthly_history = []
    for i in range(3, 0, -1):
        m = month - i
        y = year
        while m <= 0:
            m += 12
            y -= 1
        hist_total = round(sum(e.amount for e in get_monthly_expenses(user_id, m, y)), 2)
        monthly_history.append({'label': f"{_calendar.month_abbr[m]} {y}", 'total': hist_total})
    monthly_history.append({'label': f"{_calendar.month_abbr[month]} {year}", 'total': total})

    sorted_cats = sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)

    return {
        'total': total,
        'count': count,
        'avg_expense': avg_expense,
        'median_expense': median_expense,
        'std_dev': std_dev,
        'avg_daily': avg_daily,
        'max_day': max_day,
        'max_day_amount': max_day_amount,
        'top_category': top_category_name,
        'top_category_amount': round(cat_totals.get(top_category_name, 0), 2) if top_category_name else 0,
        'biggest': biggest,
        'forecast_total': forecast_total,
        'days_elapsed': days_elapsed,
        'days_in_month': days_in_month,
        'days_remaining': days_remaining,
        'outliers': outliers,
        'sorted_cats': sorted_cats,
        'cat_counts': dict(cat_counts),
        'monthly_history': monthly_history,
    }
