from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from flask_login import login_required, current_user
from datetime import datetime, date
from sqlalchemy import func, extract
import calendar
import csv
import io
from app import db
from app.models import Expense, Budget, Category
from app.helpers import get_monthly_expenses, get_budget_status, generate_insights, generate_report

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
@login_required
def dashboard():
    today = date.today()
    month = request.args.get('month', today.month, type=int)
    year  = request.args.get('year',  today.year,  type=int)
    month = min(max(month, 1), 12)

    monthly_expenses = get_monthly_expenses(current_user.id, month, year)
    monthly_total = sum(e.amount for e in monthly_expenses)

    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    prev_total = sum(e.amount for e in get_monthly_expenses(current_user.id, prev_month, prev_year))
    month_change = ((monthly_total - prev_total) / prev_total * 100) if prev_total > 0 else 0

    budgets = Budget.query.filter_by(user_id=current_user.id, month=month, year=year).all()
    total_budget = sum(b.amount for b in budgets)

    today_exps = (
        [e for e in monthly_expenses if e.date == today]
        if (month == today.month and year == today.year) else []
    )
    today_total = sum(e.amount for e in today_exps)

    recent_expenses = (Expense.query
        .filter_by(user_id=current_user.id)
        .order_by(Expense.date.desc(), Expense.created_at.desc())
        .limit(7).all())

    insights = generate_insights(current_user.id, month, year)
    budget_status = get_budget_status(current_user.id, month, year)

    greeting_hour = datetime.now().hour
    greeting = 'Good morning' if greeting_hour < 12 else 'Good afternoon' if greeting_hour < 18 else 'Good evening'

    months_list = [(i, calendar.month_name[i]) for i in range(1, 13)]
    years_list = list(range(today.year - 3, today.year + 1))

    return render_template('dashboard.html',
        monthly_total=monthly_total,
        prev_total=prev_total,
        month_change=month_change,
        total_budget=total_budget,
        budget_remaining=max(total_budget - monthly_total, 0),
        recent_expenses=recent_expenses,
        insights=insights,
        budget_status=budget_status[:6],
        today_total=today_total,
        today_count=len(today_exps),
        month_name=calendar.month_name[month],
        year=year,
        month=month,
        expense_count=len(monthly_expenses),
        greeting=greeting,
        months_list=months_list,
        years_list=years_list,
        current_real_month=today.month,
        current_real_year=today.year,
    )


@main_bp.route('/expenses')
@login_required
def expenses():
    page = request.args.get('page', 1, type=int)
    category_id = request.args.get('category', None, type=int)
    month = request.args.get('month', None, type=int)
    year_filter = request.args.get('year', None, type=int)
    search = request.args.get('search', '').strip()

    query = Expense.query.filter_by(user_id=current_user.id)
    if category_id:
        query = query.filter(Expense.category_id == category_id)
    if month and year_filter:
        query = query.filter(
            extract('month', Expense.date) == month,
            extract('year', Expense.date) == year_filter,
        )
    elif month:
        query = query.filter(extract('month', Expense.date) == month)
    elif year_filter:
        query = query.filter(extract('year', Expense.date) == year_filter)
    if search:
        query = query.filter(Expense.title.ilike(f'%{search}%'))

    total_amount = query.with_entities(func.sum(Expense.amount)).scalar() or 0
    exp_paginated = query.order_by(Expense.date.desc(), Expense.created_at.desc()).paginate(
        page=page, per_page=15, error_out=False)

    categories = Category.query.filter_by(user_id=current_user.id).all()
    months = [(i, calendar.month_name[i]) for i in range(1, 13)]
    today = date.today()
    years = list(range(today.year - 3, today.year + 1))

    return render_template('expenses.html',
        expenses=exp_paginated,
        categories=categories,
        selected_category=category_id,
        selected_month=month,
        selected_year=year_filter,
        search=search,
        total_amount=total_amount,
        months=months,
        years=years,
        current_year=today.year,
    )


@main_bp.route('/expenses/add', methods=['GET', 'POST'])
@login_required
def add_expense():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        amount_str = request.form.get('amount', '')
        expense_date = request.form.get('date', '')
        category_id = request.form.get('category_id', type=int)
        notes = request.form.get('notes', '').strip()

        errors = []
        if not title:       errors.append('Title is required.')
        if not amount_str:  errors.append('Amount is required.')
        if not expense_date: errors.append('Date is required.')
        if not category_id: errors.append('Category is required.')

        if not errors:
            try:
                amount = float(amount_str)
                if amount <= 0:
                    errors.append('Amount must be greater than zero.')
                else:
                    cat = Category.query.filter_by(id=category_id, user_id=current_user.id).first()
                    if not cat:
                        errors.append('Invalid category.')
                    else:
                        db.session.add(Expense(
                            title=title, amount=amount,
                            date=datetime.strptime(expense_date, '%Y-%m-%d').date(),
                            category_id=category_id, user_id=current_user.id, notes=notes,
                        ))
                        db.session.commit()
                        flash('Expense added successfully!', 'success')
                        return redirect(url_for('main.expenses'))
            except ValueError:
                errors.append('Invalid amount or date format.')

        for err in errors:
            flash(err, 'error')

    categories = Category.query.filter_by(user_id=current_user.id).all()
    return render_template('add_expense.html', categories=categories, expense=None, today=date.today().isoformat())


@main_bp.route('/expenses/edit/<int:expense_id>', methods=['GET', 'POST'])
@login_required
def edit_expense(expense_id):
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        amount_str = request.form.get('amount', '')
        expense_date = request.form.get('date', '')
        category_id = request.form.get('category_id', type=int)
        notes = request.form.get('notes', '').strip()
        try:
            amount = float(amount_str)
            if amount <= 0:
                flash('Amount must be greater than zero.', 'error')
            elif not Category.query.filter_by(id=category_id, user_id=current_user.id).first():
                flash('Invalid category.', 'error')
            else:
                expense.title = title
                expense.amount = amount
                expense.date = datetime.strptime(expense_date, '%Y-%m-%d').date()
                expense.category_id = category_id
                expense.notes = notes
                db.session.commit()
                flash('Expense updated successfully!', 'success')
                return redirect(url_for('main.expenses'))
        except ValueError:
            flash('Invalid data provided.', 'error')

    categories = Category.query.filter_by(user_id=current_user.id).all()
    return render_template('add_expense.html', categories=categories, expense=expense, today=date.today().isoformat())


@main_bp.route('/expenses/delete/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first_or_404()
    db.session.delete(expense)
    db.session.commit()
    flash('Expense deleted.', 'success')
    return redirect(url_for('main.expenses'))


@main_bp.route('/budgets', methods=['GET', 'POST'])
@login_required
def budgets():
    today = date.today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)

    if request.method == 'POST':
        category_id = request.form.get('category_id', type=int)
        amount = request.form.get('amount', type=float)
        b_month = request.form.get('month', type=int)
        b_year = request.form.get('year', type=int)

        if category_id and amount is not None and b_month and b_year:
            cat = Category.query.filter_by(id=category_id, user_id=current_user.id).first()
            if cat:
                existing = Budget.query.filter_by(
                    user_id=current_user.id, category_id=category_id,
                    month=b_month, year=b_year,
                ).first()
                if existing:
                    if amount > 0:
                        existing.amount = amount
                    else:
                        db.session.delete(existing)
                elif amount > 0:
                    db.session.add(Budget(
                        amount=amount, month=b_month, year=b_year,
                        category_id=category_id, user_id=current_user.id,
                    ))
                db.session.commit()
                flash('Budget updated!', 'success')
        return redirect(url_for('main.budgets', month=b_month, year=b_year))

    budget_status = get_budget_status(current_user.id, month, year)
    categories = Category.query.filter_by(user_id=current_user.id).all()
    budgeted_ids = {bs['category'].id for bs in budget_status if bs['budget'] > 0}
    unbudgeted_cats = [c for c in categories if c.id not in budgeted_ids]
    total_budget = sum(bs['budget'] for bs in budget_status if bs['budget'] > 0)
    total_spent = sum(bs['spent'] for bs in budget_status)
    months = [(i, calendar.month_name[i]) for i in range(1, 13)]
    years = list(range(today.year - 1, today.year + 2))

    return render_template('budgets.html',
        budget_status=budget_status,
        categories=categories,
        unbudgeted_cats=unbudgeted_cats,
        month=month, year=year,
        month_name=calendar.month_name[month],
        total_budget=total_budget,
        total_spent=total_spent,
        months=months, years=years,
    )


@main_bp.route('/analytics')
@login_required
def analytics():
    today = date.today()
    year = request.args.get('year', today.year, type=int)
    years = list(range(today.year - 3, today.year + 1))
    categories = Category.query.filter_by(user_id=current_user.id).all()
    return render_template('analytics.html', year=year, years=years,
        categories=categories, current_month=today.month)


@main_bp.route('/report')
@login_required
def report():
    today = date.today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)
    month = min(max(month, 1), 12)
    report_data = generate_report(current_user.id, month, year)
    months_list = [(i, calendar.month_name[i]) for i in range(1, 13)]
    years_list = list(range(today.year - 3, today.year + 1))
    return render_template('report.html',
        report=report_data,
        month=month,
        year=year,
        month_name=calendar.month_name[month],
        months_list=months_list,
        years_list=years_list,
    )


@main_bp.route('/expenses/export')
@login_required
def export_expenses():
    """Export expenses to CSV using Python's csv module."""
    category_id = request.args.get('category', None, type=int)
    month = request.args.get('month', None, type=int)
    year = request.args.get('year', None, type=int)
    search = request.args.get('search', '').strip()

    query = Expense.query.filter_by(user_id=current_user.id)
    if category_id:
        query = query.filter(Expense.category_id == category_id)
    if month and year:
        query = query.filter(
            extract('month', Expense.date) == month,
            extract('year', Expense.date) == year,
        )
    elif month:
        query = query.filter(extract('month', Expense.date) == month)
    elif year:
        query = query.filter(extract('year', Expense.date) == year)
    if search:
        query = query.filter(Expense.title.ilike(f'%{search}%'))

    expenses = query.order_by(Expense.date.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Title', 'Amount', 'Category', 'Notes'])
    for e in expenses:
        writer.writerow([
            e.date.isoformat(),
            e.title,
            f'{e.amount:.2f}',
            e.category.name if e.category else '',
            e.notes or '',
        ])

    output.seek(0)
    filename = f'expenses_{year or "all"}_{month or "all"}.csv'
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={filename}'},
    )
