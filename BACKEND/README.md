# SecureBank — Banking Web Application

A lightweight full-stack banking web application built with:

- **Frontend:** HTML5 + Bootstrap 5 + Jinja2 (in `FRONTEND/`)
- **Backend:** Python 3 + Flask (in `BACKEND/`)
- **Database:** SQLite — `BACKEND/bank.db` (auto-created on first run)

---

## Features

- Customer login with hashed-password authentication
- Session-based access control (protected routes)
- View account balance on the dashboard
- Deposit funds with server-side validation
- Withdraw funds with balance-check guard
- Transaction history (newest first)
- Custom 404 / 500 error pages
- Responsive layout via Bootstrap 5

---

## Project Structure

```
Banking-workshop/
├── FRONTEND/
│   ├── templates/
│   │   ├── layout.html       ← Base template (nav, flash messages, footer)
│   │   ├── login.html        ← Login form
│   │   ├── dashboard.html    ← Balance, deposit/withdraw forms, history
│   │   └── error.html        ← 404 / 500 error page
│   └── static/
│       └── css/
│           └── style.css     ← Custom Bootstrap overrides
│
├── BACKEND/
│   ├── app.py                ← Flask entry point, all routes
│   ├── auth.py               ← Login service, session management, auth guard
│   ├── account.py            ← Balance and customer info queries
│   ├── transactions.py       ← Deposit, withdrawal, history logic
│   ├── db.py                 ← SQLite connection layer
│   ├── bank.db               ← SQLite database (auto-created)
│   ├── requirements.txt      ← Python dependencies
│   └── tests/
│       └── test_app.py       ← Unit + integration tests
│
├── IMPLEMENTATION_PLAN.md
├── STEP_BY_STEP_IMPLEMENTATION_GUIDE.md
└── README.md
```

---

## Quick Start

### 1. Prerequisites

- Python 3.8 or higher
- pip (ships with Python 3)

### 2. Set up the virtual environment

```powershell
# From the project root
cd BACKEND
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (macOS / Linux)
# source venv/bin/activate
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Run the application

```powershell
# Still inside BACKEND/ with venv active
python app.py
```

Open your browser at **http://localhost:5000**

### 5. Demo credentials

| Username | Password     | Starting Balance |
|----------|-------------|-----------------|
| alice    | password123 | £1,500.00       |
| bob      | password456 | £750.00         |

---

## Running Tests

```powershell
# From BACKEND/ with venv active
python -m pytest tests/ -v
```

All unit and integration tests use an **in-memory SQLite database** — the production `bank.db` is never touched.

---

## Environment Variables

| Variable     | Default (dev)                        | Description                        |
|--------------|--------------------------------------|------------------------------------|
| `SECRET_KEY` | `dev-secret-key-change-in-production`| Flask session signing key          |
| `FLASK_ENV`  | *(not set)*                          | Set to `development` for debug mode |

For production, always set `SECRET_KEY` to a long random string via an environment variable:

```powershell
$env:SECRET_KEY = "your-very-long-random-secret"
python app.py
```

---

## Security Notes

- Passwords are stored as `pbkdf2:sha256` hashes via Werkzeug — never plain text.
- All SQL queries use parameterised placeholders — SQL injection is prevented.
- Flask's session cookie is cryptographically signed — client-side tampering is detected.
- Login errors always return the same message regardless of which field was wrong — prevents username enumeration.
- The Flask development server is for **local use only**. For production, use Gunicorn or Waitress behind HTTPS.

---

## Stopping the Server

Press `Ctrl + C` in the terminal running `python app.py`.
