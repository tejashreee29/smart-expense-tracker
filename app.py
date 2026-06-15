import os
from datetime import datetime, date, timedelta, timezone
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User, Expense, Budget

app = Flask(__name__)
app.config['SECRET_KEY'] = 'smart-expense-tracker-secure-key-2026'

# Ensure database directory exists
db_dir = os.path.join(app.root_path, 'database')
if not os.path.exists(db_dir):
    os.makedirs(db_dir)

app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(db_dir, 'expense_tracker.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Create database tables and apply schema updates if needed
with app.app_context():
    db.create_all()
    try:
        db.session.execute(db.text("SELECT currency FROM users LIMIT 1")).scalar()
    except Exception:
        db.session.rollback()
        try:
            db.session.execute(db.text("ALTER TABLE users ADD COLUMN currency VARCHAR(3) DEFAULT 'USD' NOT NULL"))
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            print(f"Error migrating database column 'currency': {e}")

# Template filters for dynamic formatting
@app.template_filter('currency_symbol')
def currency_symbol_filter(currency_code):
    symbols = {
        'USD': '$',
        'EUR': '€',
        'GBP': '£',
        'INR': '₹',
        'JPY': '¥',
        'CAD': 'C$',
        'AUD': 'A$',
        'CNY': '¥',
        'SGD': 'S$',
        'NZD': 'NZ$'
    }
    return symbols.get(currency_code or 'USD', '$')

@app.template_filter('format_currency')
def format_currency_filter(amount, currency_code='USD'):
    symbol = currency_symbol_filter(currency_code)
    if amount is None:
        amount = 0.0
    if amount < 0:
        return f"-{symbol}{abs(amount):,.2f}"
    return f"{symbol}{amount:,.2f}"

def format_currency(amount, currency_code='USD'):
    return format_currency_filter(amount, currency_code)

# Predefined categories
CATEGORIES = [
    'Food',
    'Travel',
    'Shopping',
    'Bills',
    'Entertainment',
    'Healthcare',
    'Education',
    'Others'
]

# Helper function to get current month expense total and budget info
def get_budget_status(user):
    today = date.today()
    start_of_month = date(today.year, today.month, 1)
    
    # Calculate end of month
    if today.month == 12:
        end_of_month = date(today.year, 12, 31)
    else:
        end_of_month = date(today.year, today.month + 1, 1) - timedelta(days=1)
        
    total_spent = db.session.query(db.func.sum(Expense.amount)).filter(
        Expense.user_id == user.id,
        Expense.expense_date >= start_of_month,
        Expense.expense_date <= end_of_month
    ).scalar() or 0.0
    
    budget_record = Budget.query.filter_by(user_id=user.id).first()
    budget_val = budget_record.monthly_budget if budget_record else 0.0
    
    remaining = budget_val - total_spent
    percentage = (total_spent / budget_val * 100) if budget_val > 0 else 0.0
    
    return {
        'total_spent': total_spent,
        'budget': budget_val,
        'remaining': remaining,
        'percentage': percentage
    }

# Context processor to make categories available in all templates
@app.context_processor
def inject_categories():
    return dict(predefined_categories=CATEGORIES)

# Authentication Routes
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Validation
        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')
            
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')
            
        # Check existing user
        user_exists = User.query.filter((User.username == username) | (User.email == email)).first()
        if user_exists:
            flash('Username or Email is already registered.', 'danger')
            return render_template('register.html')
            
        # Create user
        hashed_password = generate_password_hash(password, method='scrypt')
        new_user = User(username=username, email=email, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        login_credential = request.form.get('credential', '').strip()  # can be email or username
        password = request.form.get('password')
        
        if not login_credential or not password:
            flash('Please enter your credentials and password.', 'danger')
            return render_template('login.html')
            
        user = User.query.filter((User.email == login_credential) | (User.username == login_credential)).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=True)
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username/email or password.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

# Dashboard
@app.route('/')
@app.route('/dashboard')
@login_required
def dashboard():
    today = date.today()
    
    # Calculate stats
    # 1. Total expenses this month
    b_status = get_budget_status(current_user)
    
    # 2. Total expenses today
    total_today = db.session.query(db.func.sum(Expense.amount)).filter(
        Expense.user_id == current_user.id,
        Expense.expense_date == today
    ).scalar() or 0.0
    
    # 3. Recent Transactions (last 10 expenses)
    recent_expenses = Expense.query.filter_by(user_id=current_user.id)\
                                   .order_by(Expense.expense_date.desc(), Expense.created_at.desc())\
                                   .limit(10).all()
                                   
    # Check budget limits and set flag for warning banner
    budget_warning = None
    if b_status['budget'] > 0:
        if b_status['percentage'] >= 100:
            budget_warning = f"Alert! You have exceeded your monthly budget of {format_currency(b_status['budget'], current_user.currency)} by {format_currency(b_status['total_spent'] - b_status['budget'], current_user.currency)} ({b_status['percentage']:.1f}% spent)."
        elif b_status['percentage'] >= 80:
            budget_warning = f"Warning! You have consumed {b_status['percentage']:.1f}% of your monthly budget ({format_currency(b_status['total_spent'], current_user.currency)} of {format_currency(b_status['budget'], current_user.currency)})."

    return render_template('dashboard.html',
                           total_month=b_status['total_spent'],
                           total_today=total_today,
                           budget=b_status['budget'],
                           remaining=b_status['remaining'],
                           percentage=b_status['percentage'],
                           recent_expenses=recent_expenses,
                           budget_warning=budget_warning)

# Budget Route
@app.route('/budget/set', methods=['POST'])
@login_required
def set_budget():
    amount_str = request.form.get('monthly_budget', '').strip()
    if not amount_str:
        flash('Budget amount cannot be empty.', 'danger')
        return redirect(url_for('dashboard'))
        
    try:
        amount = float(amount_str)
        if amount < 0:
            flash('Budget must be a positive number.', 'danger')
            return redirect(url_for('dashboard'))
    except ValueError:
        flash('Invalid budget amount.', 'danger')
        return redirect(url_for('dashboard'))
        
    budget_record = Budget.query.filter_by(user_id=current_user.id).first()
    if budget_record:
        budget_record.monthly_budget = amount
    else:
        budget_record = Budget(user_id=current_user.id, monthly_budget=amount)
        db.session.add(budget_record)
        
    db.session.commit()
    flash('Monthly budget updated successfully!', 'success')
    return redirect(url_for('dashboard'))

# Expense Management (CRUD)
@app.route('/expense/add', methods=['GET', 'POST'])
@login_required
def add_expense():
    if request.method == 'POST':
        amount_str = request.form.get('amount', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        date_str = request.form.get('expense_date', '').strip()
        
        # Validation
        if not amount_str or not category or not date_str:
            flash('Amount, Category, and Date are required.', 'danger')
            return render_template('add_expense.html')
            
        try:
            amount = float(amount_str)
            if amount <= 0:
                flash('Amount must be greater than zero.', 'danger')
                return render_template('add_expense.html')
        except ValueError:
            flash('Invalid amount entered.', 'danger')
            return render_template('add_expense.html')
            
        if category not in CATEGORIES:
            flash('Invalid category selected.', 'danger')
            return render_template('add_expense.html')
            
        try:
            expense_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid date format.', 'danger')
            return render_template('add_expense.html')
            
        new_expense = Expense(
            user_id=current_user.id,
            amount=amount,
            category=category,
            description=description,
            expense_date=expense_date
        )
        db.session.add(new_expense)
        db.session.commit()
        
        # Check budget limits after adding
        status = get_budget_status(current_user)
        if status['budget'] > 0:
            if status['percentage'] >= 100:
                flash(f'Expense added! ALERT: You have exceeded your budget ({status["percentage"]:.1f}% consumed).', 'danger')
            elif status['percentage'] >= 80:
                flash(f'Expense added! WARNING: You have consumed {status["percentage"]:.1f}% of your budget.', 'warning')
            else:
                flash('Expense added successfully!', 'success')
        else:
            flash('Expense added successfully!', 'success')
            
        return redirect(url_for('dashboard'))
        
    # GET request - set default date to today
    default_date = date.today().strftime('%Y-%m-%d')
    return render_template('add_expense.html', default_date=default_date)

@app.route('/expense/edit/<int:expense_id>', methods=['GET', 'POST'])
@login_required
def edit_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)
    if expense.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        amount_str = request.form.get('amount', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        date_str = request.form.get('expense_date', '').strip()
        
        # Validation
        if not amount_str or not category or not date_str:
            flash('Amount, Category, and Date are required.', 'danger')
            return render_template('edit_expense.html', expense=expense)
            
        try:
            amount = float(amount_str)
            if amount <= 0:
                flash('Amount must be greater than zero.', 'danger')
                return render_template('edit_expense.html', expense=expense)
        except ValueError:
            flash('Invalid amount entered.', 'danger')
            return render_template('edit_expense.html', expense=expense)
            
        if category not in CATEGORIES:
            flash('Invalid category selected.', 'danger')
            return render_template('edit_expense.html', expense=expense)
            
        try:
            expense_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid date format.', 'danger')
            return render_template('edit_expense.html', expense=expense)
            
        expense.amount = amount
        expense.category = category
        expense.description = description
        expense.expense_date = expense_date
        
        db.session.commit()
        
        # Check budget alerts after update
        status = get_budget_status(current_user)
        if status['budget'] > 0:
            if status['percentage'] >= 100:
                flash(f'Expense updated! ALERT: You have exceeded your budget ({status["percentage"]:.1f}% consumed).', 'danger')
            elif status['percentage'] >= 80:
                flash(f'Expense updated! WARNING: You have consumed {status["percentage"]:.1f}% of your budget.', 'warning')
            else:
                flash('Expense updated successfully!', 'success')
        else:
            flash('Expense updated successfully!', 'success')
            
        return redirect(url_for('expenses_history'))
        
    return render_template('edit_expense.html', expense=expense)

@app.route('/expense/delete/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)
    if expense.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('dashboard'))
        
    db.session.delete(expense)
    db.session.commit()
    flash('Expense deleted successfully.', 'success')
    return redirect(request.referrer or url_for('expenses_history'))

# History / Search / Filter / Sort / Pagination
@app.route('/expenses')
@login_required
def expenses_history():
    # Filters
    category_filter = request.args.get('category', '').strip()
    start_date_str = request.args.get('start_date', '').strip()
    end_date_str = request.args.get('end_date', '').strip()
    search_query = request.args.get('search', '').strip()
    
    # Sorting
    sort_by = request.args.get('sort_by', 'date')
    sort_order = request.args.get('sort_order', 'desc')
    
    # Pagination
    page = request.args.get('page', 1, type=int)
    
    # Base query for the current user
    query = Expense.query.filter_by(user_id=current_user.id)
    
    # Apply filters
    if category_filter and category_filter in CATEGORIES:
        query = query.filter(Expense.category == category_filter)
        
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            query = query.filter(Expense.expense_date >= start_date)
        except ValueError:
            pass
            
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            query = query.filter(Expense.expense_date <= end_date)
        except ValueError:
            pass
            
    if search_query:
        query = query.filter(Expense.description.ilike(f'%{search_query}%'))
        
    # Apply sorting
    if sort_by == 'amount':
        if sort_order == 'asc':
            query = query.order_by(Expense.amount.asc(), Expense.created_at.asc())
        else:
            query = query.order_by(Expense.amount.desc(), Expense.created_at.desc())
    else:  # default 'date'
        if sort_order == 'asc':
            query = query.order_by(Expense.expense_date.asc(), Expense.created_at.asc())
        else:
            query = query.order_by(Expense.expense_date.desc(), Expense.created_at.desc())
            
    # Pagination
    pagination = query.paginate(page=page, per_page=10, error_out=False)
    expenses = pagination.items
    
    return render_template('expenses.html',
                           expenses=expenses,
                           pagination=pagination,
                           category_filter=category_filter,
                           start_date=start_date_str,
                           end_date=end_date_str,
                           search=search_query,
                           sort_by=sort_by,
                           sort_order=sort_order)

# JSON API for Chart.js dashboard visualizations
@app.route('/api/dashboard-data')
@login_required
def dashboard_data_api():
    today = date.today()
    
    # 1. Category-wise expense distribution for current month
    start_of_month = date(today.year, today.month, 1)
    if today.month == 12:
        end_of_month = date(today.year, 12, 31)
    else:
        end_of_month = date(today.year, today.month + 1, 1) - timedelta(days=1)
        
    cat_query = db.session.query(
        Expense.category, db.func.sum(Expense.amount)
    ).filter(
        Expense.user_id == current_user.id,
        Expense.expense_date >= start_of_month,
        Expense.expense_date <= end_of_month
    ).group_by(Expense.category).all()
    
    cat_distribution = {c: 0.0 for c in CATEGORIES}
    for category, total in cat_query:
        if category in cat_distribution:
            cat_distribution[category] = float(total)
            
    pie_labels = [c for c, total in cat_distribution.items() if total > 0]
    pie_data = [total for c, total in cat_distribution.items() if total > 0]
    
    # If no data this month, pre-populate to show an empty state or others
    if not pie_data:
        pie_labels = ["No Data"]
        pie_data = [0]
        
    # 2. Monthly Expense Trend (Line Chart) - Last 6 Months
    trend_labels = []
    trend_data = []
    
    # We find the start dates for the last 6 calendar months
    current_month_start = date(today.year, today.month, 1)
    months_list = []
    for i in range(5, -1, -1):
        # Determine year and month
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        months_list.append((y, m))
        
    for y, m in months_list:
        m_start = date(y, m, 1)
        if m == 12:
            m_end = date(y, 12, 31)
        else:
            m_end = date(y, m + 1, 1) - timedelta(days=1)
            
        m_total = db.session.query(db.func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.expense_date >= m_start,
            Expense.expense_date <= m_end
        ).scalar() or 0.0
        
        trend_labels.append(m_start.strftime("%b %Y"))
        trend_data.append(float(m_total))
        
    # 3. Top Spending Categories (Bar Chart) - All Time or Current Month (Let's use current month or all-time)
    # Let's do all-time top categories
    top_cats_query = db.session.query(
        Expense.category, db.func.sum(Expense.amount)
    ).filter(
        Expense.user_id == current_user.id
    ).group_by(Expense.category).order_by(db.func.sum(Expense.amount).desc()).limit(5).all()
    
    bar_labels = [c[0] for c in top_cats_query]
    bar_data = [float(c[1]) for c in top_cats_query]
    
    if not bar_data:
        bar_labels = ["No Data"]
        bar_data = [0]
        
    return jsonify({
        'currency_code': current_user.currency,
        'pie': {
            'labels': pie_labels,
            'data': pie_data
        },
        'line': {
            'labels': trend_labels,
            'data': trend_data
        },
        'bar': {
            'labels': bar_labels,
            'data': bar_data
        }
    })

# Route to update currency preference
@app.route('/update-currency', methods=['POST'])
@login_required
def update_currency():
    currency = request.form.get('currency', 'USD').strip().upper()
    SUPPORTED_CURRENCIES = ['USD', 'EUR', 'GBP', 'INR', 'JPY', 'CAD', 'AUD', 'CNY', 'SGD', 'NZD']
    if currency in SUPPORTED_CURRENCIES:
        current_user.currency = currency
        db.session.commit()
        flash(f'Currency updated to {currency} successfully!', 'success')
    else:
        flash('Invalid currency selected.', 'danger')
    return redirect(request.referrer or url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True, port=5001)
