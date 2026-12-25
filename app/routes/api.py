from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from datetime import date, timedelta
from sqlalchemy import func, extract
from collections import defaultdict
from calendar import monthrange
import calendar
from app import db
from app.models import Expense
from app.helpers import get_budget_status

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/monthly-trend')
@login_required
def monthly_trend():
    year = request.args.get('year', date.today().year, type=int)
    data = []
    for m in range(1, 13):
        total = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            extract('month', Expense.date) == m,
            extract('year', Expense.date) == year,
        ).scalar() or 0
        data.append(round(total, 2))
    return jsonify({'labels': [calendar.month_abbr[i] for i in range(1, 13)], 'data': data})


@api_bp.route('/category-breakdown')
@login_required
def category_breakdown():
    from app.models import Category
    month = request.args.get('month', date.today().month, type=int)
    year = request.args.get('year', date.today().year, type=int)
    categories = Category.query.filter_by(user_id=current_user.id).all()
    labels, data, colors = [], [], []
    for cat in categories:
        total = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.category_id == cat.id,
            extract('month', Expense.date) == month,
            extract('year', Expense.date) == year,
        ).scalar() or 0
        if total > 0:
            labels.append(f'{cat.icon} {cat.name}')
            data.append(round(total, 2))
            colors.append(cat.color)
    return jsonify({'labels': labels, 'data': data, 'colors': colors})


@api_bp.route('/daily-spending')
@login_required
def daily_spending():
    month = request.args.get('month', date.today().month, type=int)
    year = request.args.get('year', date.today().year, type=int)
    days_in_month = monthrange(year, month)[1]
    expenses = Expense.query.filter(
        Expense.user_id == current_user.id,
        extract('month', Expense.date) == month,
        extract('year', Expense.date) == year,
    ).all()
    daily = defaultdict(float)
    for e in expenses:
        daily[e.date.day] += e.amount
    return jsonify({
        'labels': list(range(1, days_in_month + 1)),
        'data': [round(daily.get(d, 0), 2) for d in range(1, days_in_month + 1)],
    })


@api_bp.route('/budget-vs-actual')
@login_required
def budget_vs_actual():
    month = request.args.get('month', date.today().month, type=int)
    year = request.args.get('year', date.today().year, type=int)
    filtered = [bs for bs in get_budget_status(current_user.id, month, year) if bs['budget'] > 0]
    return jsonify({
        'labels':  [f'{bs["category"].icon} {bs["category"].name}' for bs in filtered],
        'budgets': [bs['budget'] for bs in filtered],
        'actuals': [bs['spent'] for bs in filtered],
    })


@api_bp.route('/weekly-trend')
@login_required
def weekly_trend():
    today = date.today()
    weeks = min(max(request.args.get('weeks', 8, type=int), 2), 52)
    offset = max(request.args.get('offset', 0, type=int), 0)
    anchor = today - timedelta(weeks=offset, days=today.weekday())
    labels, totals = [], []
    for i in range(weeks - 1, -1, -1):
        week_start = anchor - timedelta(weeks=i)
        week_end = week_start + timedelta(days=6)
        total = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.date >= week_start,
            Expense.date <= week_end,
        ).scalar() or 0
        labels.append(f'Wk {week_start.strftime("%b %d")}')
        totals.append(round(total, 2))
    return jsonify({'labels': labels, 'data': totals, 'offset': offset})


@api_bp.route('/forecast')
@login_required
def forecast():
    """
    Projects end-of-month spending using a simple linear model
    (daily average × remaining days) powered by Python statistics.
    """
    import statistics as _stats
    from app.helpers import get_monthly_expenses

    today = date.today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)

    expenses = get_monthly_expenses(current_user.id, month, year)
    days_in_month = monthrange(year, month)[1]

    if not expenses:
        return jsonify({'forecast': 0, 'actual': 0, 'avg_daily': 0,
                        'days_remaining': 0, 'days_elapsed': 0, 'confidence': 'none'})

    days_elapsed = today.day if (today.year == year and today.month == month) else days_in_month
    days_remaining = max(days_in_month - days_elapsed, 0)

    # Daily buckets
    daily_map = defaultdict(float)
    for e in expenses:
        daily_map[e.date.day] += e.amount
    daily_vals = list(daily_map.values())

    total = sum(e.amount for e in expenses)
    avg_daily = total / days_elapsed if days_elapsed > 0 else 0

    # Std dev of daily spending for confidence band
    std_daily = _stats.stdev(daily_vals) if len(daily_vals) > 1 else 0
    forecast_total = round(total + avg_daily * days_remaining, 2)
    forecast_low   = round(total + max(avg_daily - std_daily, 0) * days_remaining, 2)
    forecast_high  = round(total + (avg_daily + std_daily) * days_remaining, 2)

    confidence = 'high' if len(daily_vals) >= 15 else 'medium' if len(daily_vals) >= 7 else 'low'

    return jsonify({
        'forecast': forecast_total,
        'forecast_low': forecast_low,
        'forecast_high': forecast_high,
        'actual': round(total, 2),
        'avg_daily': round(avg_daily, 2),
        'days_remaining': days_remaining,
        'days_elapsed': days_elapsed,
        'confidence': confidence,
    })
