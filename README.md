# Smart Expense Tracker

A full-stack, premium personal finance web application built with Python/Flask, SQLite, and Bootstrap. This application helps users manage budgets, log daily expenses, search/filter transaction history, and visualize their spending distribution and trends via dynamic Chart.js dashboards.

## Core Features

- **Secure User Authentication**: Registration, login, and logout. Passwords are encrypted using secure `scrypt` hashing via Werkzeug, and sessions are securely managed.
- **Expense CRUD Management**: Log new expenses (Amount, Category, Date, Description), edit existing records, and delete records.
- **Budget Tracking**: Set a monthly budget limits. View remaining budget and utilization percentages.
- **Visual Dashboards**:
  - Category-wise spending breakdown (Doughnut Chart)
  - Monthly expense trend (Line Chart with gradient fill)
  - Top spending categories (Horizontal Bar Chart)
  - List of the 10 most recent transactions
- **Advanced History Filtering**:
  - Filter by category and date ranges.
  - Case-insensitive search by description.
  - Sort dynamically by date or amount (ascending/descending).
  - Preserved-filter pagination (10 items per page).
- **Proactive Budget Warnings**: Visual notifications and flash banners when spending crosses 80% and 100% of the monthly budget.
- **Sleek Premium Design**: Rounded grid layouts, glowing elements, custom progress bar colors (Green/Orange/Red), responsive mobile-friendly interface, and subtle micro-animations.

---

## Tech Stack

- **Frontend**: HTML5, CSS3, Bootstrap 5, Chart.js, Bootstrap Icons, Google Fonts (Inter)
- **Backend**: Python 3, Flask, Flask-Login, Flask-SQLAlchemy (ORM wrapper)
- **Database**: SQLite

---

## Installation & Running Locally

### 1. Prerequisites
Make sure you have Python 3 installed on your machine.

### 2. Install Dependencies
Navigate to the root directory and install dependencies listed in `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 3. Run the App
Launch the Flask development server:
```bash
python app.py
```
The application will start running at `http://127.0.0.1:5001` (or the port specified in `app.py`).

### 4. Create an Account
Open your browser, navigate to the URL, and click **Sign Up** to register an account and start managing your expenses!
