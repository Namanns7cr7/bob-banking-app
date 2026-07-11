# Banking Web Application — Step-by-Step Implementation Guide

> **Document Type:** Implementation Instructions  
> **Version:** 1.0  
> **References:** `IMPLEMENTATION_PLAN.md`  
> **Language:** Plain English — logic and instructions only, no source code

---

## Table of Contents

1. [Environment Setup](#1-environment-setup)
2. [Backend Implementation](#2-backend-implementation)
3. [Frontend Implementation](#3-frontend-implementation)
4. [Integration Steps](#4-integration-steps)
5. [Validation Rules](#5-validation-rules)
6. [Testing](#6-testing)
7. [Deployment](#7-deployment)

---

## 1. Environment Setup

### 1.1 Prerequisites

Before writing a single line of application code, confirm the following tools are available on the machine:

- **Python 3.8 or higher** — the runtime for the Flask backend.
- **pip** — Python's package installer, which ships with Python 3.
- **A terminal / command prompt** — PowerShell on Windows, Terminal on macOS/Linux.
- **A code editor** — VS Code is recommended.
- **A modern web browser** — Chrome, Firefox, or Edge for testing the UI.

Verify Python is installed by running `python --version` in the terminal. If the version is printed, you are ready to proceed.

---

### 1.2 Create the Project Folder Structure

Manually create the following directory layout before any code is written. This keeps the project clean from day one and matches the architecture defined in `IMPLEMENTATION_PLAN.md` Section 4.

```
Banking-workshop/
├── FRONTEND/
│   ├── templates/
│   └── static/
│       ├── css/
│       └── images/
├── BACKEND/
└── (root files: IMPLEMENTATION_PLAN.md, README.md, etc.)
```

**Why this matters:** Flask needs to know where to find HTML templates and static files. Establishing the structure first avoids having to reorganise imports later.

---

### 1.3 Create and Activate a Virtual Environment

A virtual environment isolates the project's Python packages from the rest of the system. This prevents version conflicts if other Python projects exist on the same machine.

**Steps:**

1. Open a terminal and navigate to the `BACKEND/` folder.
2. Create a virtual environment by asking Python to generate an isolated environment folder — conventionally named `venv`.
3. Activate the virtual environment:
   - On **Windows**, run the activation script inside the `venv\Scripts\` folder.
   - On **macOS / Linux**, source the activation script inside `venv/bin/`.
4. Confirm activation — your terminal prompt should now show `(venv)` at the start.

**Key rule:** Always activate the virtual environment before running or installing anything for this project. Deactivate it when you are done working.

---

### 1.4 Install Dependencies

With the virtual environment active, install the packages the backend needs.

**Core packages to install via pip:**

| Package | Purpose |
|---|---|
| `flask` | The web framework — routing, templating, sessions |
| `werkzeug` | Ships with Flask; provides password hashing utilities |

Install both with a single pip command. Once installed, create a `requirements.txt` file in `BACKEND/` by asking pip to freeze the currently installed packages into that file. This file lets anyone recreate the exact same environment later with a single command.

**Checkpoint:** After installation, confirm Flask is available by asking Python to print the Flask version in the terminal.

---

### 1.5 Flask Project Initialisation

Inside the `BACKEND/` folder, create the entry-point file `app.py`. At this stage, it should only:

1. Import Flask.
2. Create the Flask application instance.
3. Set a secret key on the app — this is required for Flask's session cookie to work securely. Use a long, random string. For development, a hardcoded string is acceptable; for production, this must come from an environment variable.
4. Tell Flask where to find templates and static files — because they live in the `FRONTEND/` folder rather than the default locations, you must explicitly pass the `template_folder` and `static_folder` paths when creating the Flask app instance.
5. Add a simple test route at `/` that returns a plain text "OK" response so you can confirm the app starts correctly.

Run the app and open `http://localhost:5000` in a browser. If "OK" appears, the environment is set up correctly.

---

## 2. Backend Implementation

Work through each file in the order listed below. Each file has a single, focused responsibility. Do not mix concerns — for example, database queries belong in `db.py`, not in `app.py`.

---

### 2.1 Database Connection — `db.py`

**Purpose:** Be the single place in the codebase that opens and closes the SQLite database connection. No other file should open a raw database connection directly.

**Logic to implement:**

1. **Get connection function** — Write a function that opens a connection to `bank.db` (located in the `BACKEND/` folder). Configure the connection to return rows as dictionary-like objects so that column values can be accessed by name rather than by index. Store the connection on Flask's application context (`g`) so that the same connection is reused within a single request rather than opening a new one every time.
2. **Close connection function** — Write a teardown function that Flask calls automatically at the end of each request. It should check whether a connection was opened during that request and close it if so. Register this function with Flask's `teardown_appcontext` hook.
3. **Query helper (optional but recommended)** — Write a small helper function that accepts an SQL string and a tuple of parameters, executes the query, and returns the results. This avoids repeating the cursor/execute/fetchall pattern in every module.
4. **Initialise database function** — Write a function that creates the `Customers` and `Transactions` tables if they do not already exist, then inserts one or two seed customer rows so there is data to log in with. Call this function once when the app starts.

**Key behaviour:** Using parameterised queries (placeholders like `?`) for all database operations is mandatory. Never concatenate user input directly into an SQL string — this prevents SQL injection.

---

### 2.2 Authentication Module — `auth.py`

**Purpose:** Handle everything related to proving who the user is and managing their session.

**Logic to implement:**

1. **Login service function** — Accept a username and a plain-text password. Query the Customers table for a row matching the username. If no row is found, return a failure result immediately — do not reveal whether it was the username or password that was wrong. If a row is found, use Werkzeug's `check_password_hash` function to compare the submitted password against the stored hash. Return success with the customer's ID and name if they match, or failure if they do not.

2. **Session creation logic** — After a successful login check, store the customer's ID in Flask's `session` dictionary. This is a server-side session — Flask signs the cookie, so the client cannot tamper with it. Also store the customer's display name in the session so it can be shown in the UI without a database query on every page load.

3. **Auth guard decorator** — Write a Python decorator (a wrapper function) that can be applied to any route. When applied, it checks whether a `customer_id` key exists in the current session. If the key is missing, it redirects the request to the login page. If the key is present, it allows the request to continue normally. This decorator is what protects all dashboard, deposit, and withdrawal routes.

4. **Logout service function** — Call Flask's `session.clear()` to remove all session data. Redirect the user to the login page. This ensures the session cookie is invalidated and the user must log in again to access protected pages.

---

### 2.3 Account Module — `account.py`

**Purpose:** Read and return account data for the currently logged-in customer. Contains no write operations.

**Logic to implement:**

1. **Get balance function** — Accept a customer ID as input. Query the Customers table for the balance column of the matching row. Return the balance value as a number.
2. **Get customer info function** — Accept a customer ID. Query the Customers table for the customer's display name and account number. Return these as a dictionary so the dashboard can show a personalised greeting and account reference.

**Key behaviour:** These functions should be pure data lookups — no session access, no Flask imports. They receive a customer ID and return data. This keeps them easy to test independently.

---

### 2.4 Transaction Module — `transactions.py`

**Purpose:** Process deposits and withdrawals, and retrieve transaction history.

**Logic to implement:**

1. **Deposit function** — Accept a customer ID and an amount. Before touching the database, validate that the amount is a positive number greater than zero (validation rules are detailed in Section 5). If valid, perform two database operations in sequence: first, increase the customer's balance by the deposit amount; second, insert a new row into the Transactions table recording the type ("deposit"), the amount, and the timestamp. Return a success result with a confirmation message.

2. **Withdraw function** — Accept a customer ID and an amount. Validate that the amount is positive. Then fetch the customer's current balance. If the requested withdrawal amount exceeds the current balance, return a failure result with an "insufficient funds" message — do not proceed to the database write. If the balance is sufficient, perform two database operations: decrease the balance by the withdrawal amount, and insert a transaction record of type "withdrawal". Return a success result.

3. **Transaction history function** — Accept a customer ID and an optional limit (e.g., return the last 10 transactions). Query the Transactions table for all rows belonging to that customer, ordered by timestamp descending so the most recent appears first. Return the list of transaction dictionaries.

**Key behaviour:** The balance update and the transaction record insert should behave as a single unit — if the insert fails after the balance update, the balance change should be rolled back. Use a database transaction (wrapping both operations in a `BEGIN` / `COMMIT` / `ROLLBACK` block) to guarantee this.

---

### 2.5 Flask Routes — `app.py`

**Purpose:** Be the single place that defines URL endpoints and wires them to the correct service functions from other modules.

**Routes to define:**

| Method | URL | Behaviour |
|---|---|---|
| GET | `/` | Redirect to `/login` |
| GET | `/login` | Render the login page template |
| POST | `/login` | Call the auth login service; on success redirect to `/dashboard`, on failure re-render login with error message |
| GET | `/dashboard` | Protected; call account and transaction services; render dashboard template with balance and history |
| POST | `/deposit` | Protected; call the deposit service; flash success or error message; redirect to `/dashboard` |
| POST | `/withdraw` | Protected; call the withdraw service; flash success or error message; redirect to `/dashboard` |
| GET | `/logout` | Call the logout service; redirect to `/login` |

**Key behaviour per route:**

- **GET `/login`** — If a session already exists (user is already logged in), redirect directly to `/dashboard` instead of showing the login form again.
- **POST `/login`** — Read the submitted username and password from the form data. Pass them to the auth service. Never log or print the raw password anywhere.
- **GET `/dashboard`** — Apply the auth guard decorator. Read the customer ID from the session. Call `account.get_balance()` and `transactions.get_history()`. Pass the results as template variables to `dashboard.html`.
- **POST `/deposit` and POST `/withdraw`** — Apply the auth guard decorator. Read the amount from the form data. Convert it to a float before passing to the service (it arrives as a string from the form). Use Flask's `flash()` function to pass the service's success or error message to the template. Always redirect after a POST — this prevents form resubmission on browser refresh (the Post/Redirect/Get pattern).

---

### 2.6 Session Management

Flask sessions work by storing a signed cookie in the browser. The cookie contains a session ID that maps to server-side data. Here is how to use it correctly throughout the application:

- **Setting session data:** After a successful login, write `session['customer_id'] = <id>` and `session['customer_name'] = <name>`. This is the only place session data should be written.
- **Reading session data:** In any protected route or template, read from the session dictionary using `.get()` rather than direct key access to avoid `KeyError` if the key is unexpectedly missing.
- **Clearing session data:** On logout, call `session.clear()` to remove all keys at once. Do not manually delete individual keys.
- **Session expiry:** By default, Flask sessions expire when the browser is closed. For this phase, this is acceptable behaviour.
- **Secret key requirement:** Flask uses the `SECRET_KEY` to sign the session cookie. Without it, sessions will not work. The secret key must be set before any route is hit.

---

### 2.7 Error Handling

Rather than letting unhandled exceptions crash the app with a generic 500 error page, register custom error handlers in `app.py`:

- **404 Not Found** — Register a handler that renders a simple "Page not found" message. This is shown when a user navigates to a URL that does not exist.
- **500 Internal Server Error** — Register a handler that renders a generic "Something went wrong" message. Log the actual exception details to the console (using Python's `print` or the `logging` module) for debugging, but never expose raw stack traces to the user.
- **Input errors** — These are handled at the route level, not as Flask error handlers. If a form submission contains invalid input (wrong type, missing field, out-of-range value), the route catches the problem, sets a flash message, and redirects back to the originating page.

---

## 3. Frontend Implementation

All HTML files live in `FRONTEND/templates/`. Flask is configured to look in this folder, so any call to `render_template('login.html')` in the backend will find the file correctly.

---

### 3.1 Base Layout — `layout.html`

**Purpose:** Define the shared HTML skeleton that all other pages inherit from, so navigation, Bootstrap styles, and flash messages are written once and reused everywhere.

**What to include:**

1. **HTML5 doctype and `<head>` block** — Include the Bootstrap 5 CSS link (CDN), the page `<title>` tag (made dynamic so each page can set its own title), and a viewport meta tag for responsive behaviour.
2. **Navigation bar** — Use Bootstrap's `navbar` component. Show the bank's name on the left. On the right, if a user is logged in (check for the session variable in the template), show a welcome message with their name and a "Logout" link. If not logged in, show nothing or just the bank name.
3. **Flash message block** — Iterate over Flask's flashed messages and render each one as a Bootstrap `alert` component. Map the flash categories (`success`, `error`, `warning`) to Bootstrap's `alert-success`, `alert-danger`, `alert-warning` classes. This block must appear once in the layout so every page inherits it automatically.
4. **Content block** — Define a Jinja2 `{% block content %}` placeholder. Child templates fill this block with their own page content.
5. **Footer** — A minimal footer showing the bank name and year.

---

### 3.2 Login Page — `login.html`

**Purpose:** Collect the customer's username and password and submit them to the backend.

**What to include:**

1. Extend `layout.html` using Jinja2's `{% extends %}` tag so the nav and flash messages are inherited automatically.
2. A centred card (Bootstrap `card` component) containing:
   - A heading: "Customer Login".
   - A form with `method="POST"` and `action="/login"`.
   - A text input field for the username, marked as required.
   - A password input field, marked as required.
   - A submit button styled with Bootstrap's `btn-primary` class.
3. No client-side validation logic — the form submits and the backend handles all checks.

**UX behaviour:** If the login fails, the backend flashes an error message and re-renders this page. The flash message block in `layout.html` will display it automatically. Do not pre-fill the password field on re-render.

---

### 3.3 Dashboard Page — `dashboard.html`

**Purpose:** Show the customer's account summary, recent transaction history, and provide access to the deposit and withdrawal actions.

**Sections to include:**

1. **Account summary card** — Display the customer's name, account number, and current balance. The balance should be visually prominent (larger font, bold). These values are passed in as template variables from the `/dashboard` route.

2. **Deposit form** — A Bootstrap card with a heading "Deposit Funds". Contains a single number input for the amount (minimum value 0.01, required) and a submit button. The form posts to `/deposit`.

3. **Withdrawal form** — A Bootstrap card with a heading "Withdraw Funds". Same structure as the deposit form, but posts to `/withdraw`.

4. **Transaction history table** — A Bootstrap-styled `<table>` with columns for Date/Time, Type, and Amount. Iterate over the transaction list passed from the backend using a Jinja2 `{% for %}` loop. If the list is empty, show a row with the message "No transactions yet." Colour-code the Type column — use Bootstrap's `text-success` for deposits and `text-danger` for withdrawals.

**Layout suggestion:** Use Bootstrap's grid system. Place the account summary card at the top full-width. Place the deposit and withdrawal forms side-by-side in a two-column grid. Place the transaction history table below, full-width.

---

### 3.4 Deposit Form (embedded in `dashboard.html`)

The deposit form is part of the dashboard rather than a separate page. When designing it:

- The amount input should only accept numbers. Use `type="number"` with `step="0.01"` and `min="0.01"` to guide the user toward valid input at the browser level.
- Add a label that makes the field's purpose clear: "Amount to Deposit (£)".
- The submit button text should be "Deposit".
- On submission, the form posts to `/deposit`. The backend validates, processes, and then redirects back to `/dashboard` with a flash message.

---

### 3.5 Withdraw Form (embedded in `dashboard.html`)

Same structure as the deposit form, but:

- The label should read "Amount to Withdraw (£)".
- The submit button text should be "Withdraw".
- The form posts to `/withdraw`.
- The available balance is visible on the same page (in the account summary card), which helps the user know their limit before submitting.

---

### 3.6 Bootstrap Layout Principles

Use Bootstrap 5 throughout. The key classes and components to rely on:

| Bootstrap Feature | Where to Use |
|---|---|
| `container` / `container-fluid` | Wrap all page content to centre and constrain width |
| `row` / `col-md-*` | Side-by-side layout for deposit and withdrawal forms |
| `card` | Wrap each major section (account summary, forms, table) |
| `navbar` | Top navigation bar in `layout.html` |
| `alert alert-*` | Flash messages (success, danger, warning) |
| `table table-striped` | Transaction history table |
| `btn btn-primary` / `btn-danger` | Action buttons |
| `form-control` | Style all input fields |
| `form-label` | Label text above inputs |

**Responsive behaviour:** Bootstrap's grid is mobile-first. A two-column layout on desktop (`col-md-6`) automatically stacks to single column on small screens — no custom CSS is needed for this.

---

## 4. Integration Steps

### 4.1 Connecting Flask to SQLite

These are the steps to verify the backend-to-database connection works end-to-end before involving the frontend:

1. **Confirm `db.py` path resolution** — The path to `bank.db` in `db.py` should be constructed relative to the `BACKEND/` folder using Python's `os.path` or `pathlib`. Never use a hardcoded absolute path.

2. **Initialise the database on startup** — In `app.py`, call the database initialisation function from `db.py` inside Flask's application context (wrap it in `with app.app_context()`). This ensures tables are created and seed data is inserted the first time the app runs. On subsequent runs, the `CREATE TABLE IF NOT EXISTS` logic means it will not duplicate data.

3. **Verify seed data** — After running the app for the first time, open `bank.db` with any SQLite browser tool (e.g., DB Browser for SQLite) and confirm the Customers table has at least one row and that the password field contains a hash string, not plain text.

4. **Test database queries in isolation** — Before wiring routes, write a small temporary test script that imports `db.py` and calls each query function directly in the terminal to confirm they return the expected data shapes.

---

### 4.2 Connecting Frontend to Flask Routes

1. **Template folder registration** — Confirm that when the Flask app is created, the `template_folder` argument points to `../FRONTEND/templates` (relative to `BACKEND/`). Similarly, `static_folder` should point to `../FRONTEND/static`. Without these, Flask will look in the wrong location and return template-not-found errors.

2. **Form `action` attributes** — Every HTML form's `action` attribute must exactly match a route URL defined in `app.py`. Use Flask's `url_for()` function inside Jinja2 templates (e.g., `{{ url_for('login') }}`) rather than hardcoding paths. This means if a route URL ever changes, the templates update automatically.

3. **Template variable names** — The variable names passed from a route's `render_template()` call must exactly match the Jinja2 variable names used in the template. Define and agree on these names before writing templates (e.g., `balance`, `transactions`, `customer_name`).

4. **Flash message flow** — In the route, call `flash('message text', 'category')`. In `layout.html`, iterate over `get_flashed_messages(with_categories=True)`. Confirm this works by temporarily adding a flash call to a route and verifying the message appears on the next page load.

5. **POST/Redirect/GET discipline** — Every route that handles a POST request (login, deposit, withdraw) must end with a `redirect()` call, not a `render_template()` call. This prevents the "Do you want to resubmit the form?" browser dialog when the user refreshes a page after a transaction.

---

## 5. Validation Rules

Validation happens in two layers: browser-level (HTML attributes) and server-level (Python logic). Server-level validation is mandatory and authoritative. Browser-level validation is a convenience only — it can always be bypassed.

---

### 5.1 Login Validation

| Rule | Where Enforced | Logic |
|---|---|---|
| Username is required | Server | If the submitted username field is empty or whitespace-only, reject immediately with "Username is required" |
| Password is required | Server | If the submitted password field is empty, reject with "Password is required" |
| Username must exist | Server | Query the database; if no matching row is found, return a generic "Invalid username or password" — do not specify which field is wrong |
| Password must match hash | Server | Use `check_password_hash` to compare; if it returns False, return the same generic error message |
| Input length limits | Server | Reject usernames longer than 50 characters and passwords longer than 128 characters to prevent oversized input attacks |

**Security note:** Always return the same error message regardless of whether the username or the password was wrong. Different messages for each case allow an attacker to enumerate valid usernames.

---

### 5.2 Balance Validation

| Rule | Where Enforced | Logic |
|---|---|---|
| Balance is always a number | Database | Store balance as a numeric type (REAL in SQLite); never as a string |
| Balance cannot be negative | Server (on withdraw) | Before writing the new balance, confirm `current_balance - amount >= 0` |
| Balance is read-only from the UI | Server | The balance is never submitted by a form — it is always calculated from the database |

---

### 5.3 Deposit Validation

| Rule | Logic |
|---|---|
| Amount is required | If the field is empty or missing, reject with "Amount is required" |
| Amount must be numeric | Attempt to convert the input to a float; if it raises a ValueError, reject with "Amount must be a number" |
| Amount must be positive | If `amount <= 0`, reject with "Deposit amount must be greater than zero" |
| Amount must have at most 2 decimal places | Round the validated float to 2 decimal places before storing to prevent floating-point precision issues (e.g., 10.123456 becomes 10.12) |
| Amount must not exceed a reasonable maximum | Optionally reject amounts above a business-defined ceiling (e.g., £1,000,000) to prevent data integrity issues |

---

### 5.4 Withdrawal Validation

| Rule | Logic |
|---|---|
| Amount is required | Same as deposit — reject empty input |
| Amount must be numeric | Same conversion check as deposit |
| Amount must be positive | If `amount <= 0`, reject with "Withdrawal amount must be greater than zero" |
| Amount must not exceed current balance | Fetch the current balance first; if `amount > balance`, reject with "Insufficient funds" |
| Amount must have at most 2 decimal places | Same rounding rule as deposit |

**Order of checks:** Always validate the format and sign of the amount before fetching the balance. There is no reason to hit the database if the input is clearly invalid.

---

## 6. Testing

### 6.1 Unit Tests

Unit tests verify individual functions in isolation, without starting the Flask server or touching the real database.

**What to test and how:**

| Module | Function to Test | What to Verify |
|---|---|---|
| `auth.py` | Login service | Returns success when given correct username and matching password hash; returns failure for wrong password; returns failure for unknown username |
| `auth.py` | Auth guard | Redirects to login when no session key is present; allows through when session key exists |
| `transactions.py` | Deposit | Returns success and correct new balance for valid positive input; returns error for zero and negative input |
| `transactions.py` | Withdraw | Returns success for valid amount within balance; returns "insufficient funds" for amount exceeding balance; returns error for non-positive input |
| `account.py` | Get balance | Returns a numeric value for a valid customer ID; handles missing customer ID gracefully |

**How to set up unit tests:**

- Use Python's built-in `unittest` module or `pytest` (install via pip).
- For tests that require database access, create an in-memory SQLite database (`":memory:"`) in the test setup so tests run fast and do not pollute `bank.db`.
- Each test function should set up its own state (create test customer records), run the function under test, and assert the outcome. Clean up after each test.

---

### 6.2 Integration Tests

Integration tests verify that the components work together correctly — Flask routes, service functions, and the database all interacting as a real request/response cycle.

**How to set up:**

- Use Flask's built-in test client (`app.test_client()`). This lets you simulate HTTP requests without running a real server.
- Set Flask's `TESTING` configuration flag to `True` before running tests.
- Use a separate test database (an in-memory SQLite instance or a separate `test_bank.db` file) — never run integration tests against the development `bank.db`.

**Scenarios to test:**

| Scenario | Steps | Expected Outcome |
|---|---|---|
| Successful login | POST to `/login` with valid credentials | Redirect to `/dashboard`; session contains `customer_id` |
| Failed login | POST to `/login` with wrong password | Stay on `/login`; flash error message visible |
| Dashboard access when logged in | GET `/dashboard` with valid session | 200 response; balance and transactions visible in response body |
| Dashboard access when not logged in | GET `/dashboard` with no session | Redirect to `/login` |
| Successful deposit | POST to `/deposit` with amount=100, valid session | Redirect to `/dashboard`; balance increases by 100 in the database |
| Deposit with invalid amount | POST to `/deposit` with amount=-50 | Redirect back with error flash; balance unchanged in database |
| Successful withdrawal | POST to `/withdraw` with amount within balance | Redirect to `/dashboard`; balance decreases correctly |
| Withdrawal exceeding balance | POST to `/withdraw` with amount > balance | Redirect back with "Insufficient funds" flash; balance unchanged |
| Logout | GET `/logout` with valid session | Redirect to `/login`; session is cleared |

---

### 6.3 Manual Testing Checklist

Run through this checklist in the browser before considering the application complete. Check each item off manually.

**Authentication flow:**
- [ ] Opening the app root URL redirects to the login page
- [ ] Submitting an empty login form shows a validation error
- [ ] Submitting incorrect credentials shows "Invalid username or password"
- [ ] Submitting correct credentials redirects to the dashboard
- [ ] Navigating to `/dashboard` without logging in redirects to login
- [ ] The nav bar shows the customer's name after login
- [ ] Clicking "Logout" redirects to login and clears the session (pressing back does not return to dashboard)

**Dashboard:**
- [ ] The correct balance is displayed after login
- [ ] Recent transactions are listed in newest-first order
- [ ] The "No transactions yet" message appears for a fresh account
- [ ] The deposit and withdrawal forms are visible

**Deposit:**
- [ ] Submitting a valid deposit amount updates the balance on the dashboard
- [ ] A success flash message appears after a deposit
- [ ] A new transaction row appears in the history table
- [ ] Submitting a zero amount shows a validation error and does not change the balance
- [ ] Submitting a negative amount shows a validation error
- [ ] Submitting non-numeric text shows a validation error

**Withdrawal:**
- [ ] Submitting a valid withdrawal amount reduces the balance correctly
- [ ] A success flash message appears after a withdrawal
- [ ] A new transaction row appears in the history table
- [ ] Attempting to withdraw more than the balance shows "Insufficient funds"
- [ ] Submitting zero or negative values shows a validation error

**Responsive layout:**
- [ ] All pages look correct on a desktop-width browser window
- [ ] All pages stack correctly when the browser is resized to mobile width
- [ ] No horizontal scrollbar appears at any viewport size

---

## 7. Deployment

### 7.1 Run Locally (Development)

Follow these steps to run the application on a local machine:

1. **Navigate to the `BACKEND/` folder** in a terminal.
2. **Activate the virtual environment** (see Section 1.3).
3. **Set the Flask environment variables:**
   - Set `FLASK_APP` to `app.py` so Flask knows which file is the entry point.
   - Set `FLASK_ENV` to `development` to enable debug mode, which shows helpful error messages and automatically reloads the server when code changes.
4. **Run the Flask development server** using the `flask run` command.
5. **Open a browser** and navigate to `http://localhost:5000`.

The application is now running. Any changes to Python files will trigger an automatic server reload. Changes to HTML templates take effect on the next browser refresh without a restart.

**Stopping the server:** Press `Ctrl + C` in the terminal.

---

### 7.2 Production Considerations

The Flask development server (used in Section 7.1) is not suitable for production use. It is single-threaded, not hardened against attacks, and will display raw error messages. The following changes are required before deploying to any environment accessible outside localhost:

| Concern | Recommendation |
|---|---|
| **Web server** | Replace `flask run` with a production WSGI server such as **Gunicorn** (Linux/macOS) or **Waitress** (Windows). These handle concurrent requests safely. |
| **Secret key** | Move the Flask `SECRET_KEY` out of `app.py` and into an environment variable. Never commit a real secret key to version control. |
| **Debug mode** | Set `FLASK_ENV=production` and ensure `DEBUG=False`. Debug mode in production exposes an interactive debugger that allows arbitrary code execution. |
| **HTTPS / TLS** | Serve the application behind a reverse proxy such as **Nginx** or **Caddy** that terminates TLS. Without HTTPS, session cookies and passwords travel in plaintext over the network. |
| **Database** | SQLite is appropriate for low-traffic deployments. For higher load, migrate to PostgreSQL or MySQL using the same Flask-compatible query patterns. |
| **Static files** | In production, serve `FRONTEND/static/` directly from Nginx rather than through Flask, which is more efficient. |
| **Error logging** | Configure Python's `logging` module to write errors to a file rather than stdout, and integrate with a monitoring service if available. |
| **Password policy** | If self-registration is added in a future phase, enforce minimum password length (at least 8 characters) and hash strength (use `pbkdf2:sha256` with a high iteration count, which Werkzeug does by default). |
| **Dependency pinning** | Before deploying, regenerate `requirements.txt` with exact version numbers (`pip freeze`) to ensure the production environment matches development precisely. |

---

*End of Step-by-Step Implementation Guide — Banking Web Application v1.0*
