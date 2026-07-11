# Banking Web Application — Implementation Plan

> **Document Type:** High-Level Planning  
> **Version:** 1.0  
> **Status:** Draft

---

## Table of Contents

1. [Solution Overview](#1-solution-overview)
2. [High-Level Architecture](#2-high-level-architecture)
3. [Component Design](#3-component-design)
4. [Folder Structure](#4-folder-structure)
5. [Module Breakdown](#5-module-breakdown)
6. [Implementation Roadmap](#6-implementation-roadmap)

---

## 1. Solution Overview

### 1.1 Objective

Deliver a lightweight, browser-based banking web application that allows customers to securely log in, view their account balance, and perform basic fund transactions (deposit and withdrawal) through a clean, responsive interface.

### 1.2 Scope

| In Scope | Out of Scope |
|---|---|
| Customer login / logout | Admin portal |
| View account balance | Multi-currency support |
| Deposit funds | Inter-bank transfers |
| Withdraw funds | Mobile native app |
| Session-based access control | Third-party payment gateways |
| Basic transaction history on dashboard | Regulatory / compliance reporting |

### 1.3 Users

| Role | Description |
|---|---|
| **Customer** | Authenticated bank customer who manages their own account |

> No admin or teller roles are in scope for this phase.

### 1.4 Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | A customer must be able to log in using a username and password |
| FR-02 | An authenticated customer must be able to view their current balance |
| FR-03 | An authenticated customer must be able to deposit a positive amount |
| FR-04 | An authenticated customer must be able to withdraw an amount not exceeding the current balance |
| FR-05 | A customer must be able to log out and terminate their session |
| FR-06 | The dashboard must display a summary of recent transactions |
| FR-07 | Unauthenticated requests must be redirected to the login page |

### 1.5 Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | **Security** — Passwords must be stored as hashed values; sessions must be invalidated on logout |
| NFR-02 | **Usability** — UI must be responsive and functional on desktop and mobile browsers |
| NFR-03 | **Maintainability** — Clear separation between frontend, backend, and data layers |
| NFR-04 | **Performance** — Page responses must complete within 2 seconds on a local environment |
| NFR-05 | **Portability** — Application must run on any OS with Python 3.x and a modern browser |

### 1.6 Assumptions

- A single SQLite file is sufficient for this phase; no concurrent multi-user load testing is required.
- Customer accounts are pre-seeded in the database; self-registration is out of scope.
- The application runs on a local or internal network; TLS/HTTPS is not configured at this stage.
- Bootstrap 5 is loaded via CDN; no custom design system is required.
- Flask's built-in development server is acceptable for this phase.

---

## 2. High-Level Architecture

### 2.1 Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                        BROWSER                          │
│                                                         │
│   ┌──────────────────────────────────────────────────┐  │
│   │              FRONTEND  (HTML + Bootstrap)        │  │
│   │                                                  │  │
│   │   login.html  │  dashboard.html  │  layout.html  │  │
│   └──────────────────────┬───────────────────────────┘  │
└──────────────────────────┼──────────────────────────────┘
                           │  HTTP Request / Response
                           ▼
┌─────────────────────────────────────────────────────────┐
│                   BACKEND  (Python Flask)               │
│                                                         │
│   ┌──────────┐  ┌──────────┐  ┌──────────────────────┐ │
│   │   Auth   │  │ Account  │  │    Transaction       │ │
│   │  Module  │  │  Module  │  │       Module         │ │
│   └──────────┘  └──────────┘  └──────────────────────┘ │
│                                                         │
│   ┌─────────────────────────────────────────────────┐   │
│   │              Flask Session Manager              │   │
│   └─────────────────────────────────────────────────┘   │
│                           │                             │
│                    SQLite ORM / DB                       │
└──────────────────────────┬──────────────────────────────┘
                           │  SQL Queries
                           ▼
┌─────────────────────────────────────────────────────────┐
│                  DATABASE  (SQLite)                     │
│                                                         │
│        bank.db  ─  Customers  │  Transactions           │
└─────────────────────────────────────────────────────────┘
```

### 2.2 Frontend → Backend → Database Interaction

```
Browser                Flask Backend               SQLite
   │                        │                         │
   │── POST /login ─────────▶                         │
   │                        │── query customer ──────▶│
   │                        │◀─ customer record ──────│
   │◀─ redirect /dashboard ─│                         │
   │                        │                         │
   │── GET /dashboard ──────▶                         │
   │                        │── query balance ───────▶│
   │                        │── query transactions ──▶│
   │                        │◀─ data rows ────────────│
   │◀─ rendered dashboard ──│                         │
   │                        │                         │
   │── POST /deposit ───────▶                         │
   │                        │── update balance ──────▶│
   │                        │── insert transaction ──▶│
   │◀─ redirect /dashboard ─│                         │
   │                        │                         │
   │── POST /logout ────────▶                         │
   │                        │── clear session         │
   │◀─ redirect /login ─────│                         │
```

### 2.3 Request Lifecycle

1. **Client** submits an HTTP request from the browser (form submit or page load).
2. **Flask Router** matches the URL to the appropriate route handler.
3. **Auth Guard** checks whether a valid session exists; unauthenticated requests are redirected to `/login`.
4. **Business Logic** in the relevant module validates input and performs the operation.
5. **Database Layer** executes the required read/write against `bank.db`.
6. **Response** is rendered as an HTML page (Jinja2 template) and returned to the browser.

---

## 3. Component Design

### 3.1 Frontend Responsibilities

| Responsibility | Detail |
|---|---|
| **Presentation** | Render HTML pages using Bootstrap 5 grid and components |
| **Forms** | Collect login credentials, deposit amount, withdrawal amount |
| **Navigation** | Provide links between login, dashboard, and logout |
| **Feedback** | Display success/error flash messages returned by the backend |
| **Responsive layout** | Ensure usability on both desktop and mobile viewports |
| **No business logic** | All validation and computation is delegated to the backend |

> Jinja2 templating (served by Flask) is used for dynamic content injection; there is no separate JavaScript framework.

### 3.2 Backend Responsibilities

| Responsibility | Detail |
|---|---|
| **Routing** | Map URL endpoints to handler functions |
| **Authentication** | Verify credentials, create/destroy Flask sessions |
| **Session guard** | Protect routes that require a logged-in user |
| **Input validation** | Reject invalid or malicious inputs before touching the database |
| **Business logic** | Enforce withdrawal limits, calculate new balances |
| **Template rendering** | Render Jinja2 templates with context data |
| **Flash messaging** | Pass success/error feedback to the frontend |

### 3.3 Database Responsibilities

| Responsibility | Detail |
|---|---|
| **Persistent storage** | Store customer records and transaction history in `bank.db` |
| **Data integrity** | Enforce constraints (e.g., balance cannot go negative) |
| **Query execution** | Respond to SELECT, INSERT, and UPDATE operations from the backend |
| **Portability** | Single-file SQLite database; no server process required |

---

## 4. Folder Structure

```
Banking-workshop/
│
├── FRONTEND/                   # All browser-facing assets
│   ├── templates/              # Jinja2 HTML templates rendered by Flask
│   │   ├── layout.html         # Base template with nav, Bootstrap CDN link
│   │   ├── login.html          # Login form page
│   │   └── dashboard.html      # Balance, transaction history, deposit/withdraw forms
│   └── static/                 # Static assets served directly by Flask
│       ├── css/                # Custom stylesheet overrides (minimal)
│       └── images/             # Logo or branding assets (if any)
│
├── BACKEND/                    # All server-side Python code
│   ├── app.py                  # Flask application entry point; registers routes
│   ├── auth.py                 # Login, logout, session management logic
│   ├── account.py              # Balance retrieval logic
│   ├── transactions.py         # Deposit, withdrawal, transaction history logic
│   ├── db.py                   # Database connection helper; query utilities
│   ├── bank.db                 # SQLite database file (auto-created on first run)
│   └── requirements.txt        # Python dependencies (Flask, etc.)
│
├── IMPLEMENTATION_PLAN.md      # This document
└── README.md                   # Setup and run instructions
```

| Folder / File | Responsibility |
|---|---|
| `FRONTEND/templates/` | HTML pages injected with server data via Jinja2 |
| `FRONTEND/static/` | CSS and image files served without processing |
| `BACKEND/app.py` | Wires all modules together; Flask app factory |
| `BACKEND/auth.py` | Handles credential verification and session lifecycle |
| `BACKEND/account.py` | Reads and exposes account balance data |
| `BACKEND/transactions.py` | Processes deposits, withdrawals, and history queries |
| `BACKEND/db.py` | Centralises all SQLite connection and query logic |
| `BACKEND/bank.db` | Persistent data store; single file, zero-config |
| `BACKEND/requirements.txt` | Reproducible Python environment specification |

---

## 5. Module Breakdown

### 5.1 Authentication Module (`auth.py`)

**Purpose:** Control who can access the application.

| Function | Description |
|---|---|
| Login handler | Accept POST from login form, validate username/password against hashed DB record |
| Session creation | On success, write customer ID into Flask session |
| Auth guard | Decorator/function checked by all protected routes |
| Logout handler | Clear Flask session and redirect to login page |

**Key interactions:** Reads from the Customers table; writes to the Flask session cookie.

---

### 5.2 Dashboard Module (rendered via `app.py` + templates)

**Purpose:** Provide the customer's home screen after login.

| Function | Description |
|---|---|
| Balance display | Retrieve and render current account balance |
| Recent transactions | Pull the last N transactions and render as a table |
| Action links | Surface deposit and withdrawal form entry points |

**Key interactions:** Reads from Customers and Transactions tables; passes context to `dashboard.html`.

---

### 5.3 Account Management Module (`account.py`)

**Purpose:** Expose read-only account data to the rest of the application.

| Function | Description |
|---|---|
| Get balance | Query and return the current balance for a given customer ID |
| Get customer info | Return non-sensitive profile data for display (name, account number) |

**Key interactions:** Reads from the Customers table via `db.py`.

---

### 5.4 Transaction Module (`transactions.py`)

**Purpose:** Handle all fund movement operations.

| Function | Description |
|---|---|
| Deposit | Validate positive amount, update balance, record transaction |
| Withdraw | Validate amount ≤ balance, update balance, record transaction |
| Transaction history | Query and return ordered list of past transactions for the dashboard |

**Key interactions:** Reads and writes to Customers and Transactions tables via `db.py`; returns flash messages to Flask routes.

---

## 6. Implementation Roadmap

### 6.1 Development Phases

```
Phase 1 — Project Setup          [Day 1]
Phase 2 — Database & Backend     [Day 2–3]
Phase 3 — Frontend Templates     [Day 4]
Phase 4 — Integration & Testing  [Day 5]
Phase 5 — Polish & Handover      [Day 6]
```

| Phase | Tasks | Deliverable |
|---|---|---|
| **Phase 1 — Setup** | Create folder structure, initialise Flask app, install dependencies, connect SQLite | Runnable skeleton app at `http://localhost:5000` |
| **Phase 2 — Backend** | Implement `db.py`, `auth.py`, `account.py`, `transactions.py`; wire routes in `app.py` | All API endpoints functional (testable via browser / curl) |
| **Phase 3 — Frontend** | Build `layout.html`, `login.html`, `dashboard.html` with Bootstrap 5 | Fully styled, responsive pages connected to backend routes |
| **Phase 4 — Integration** | End-to-end flow testing (login → dashboard → deposit → withdraw → logout); bug fixes | Stable, fully integrated application |
| **Phase 5 — Polish** | Flash message styling, edge-case input handling, README documentation | Handover-ready deliverable |

### 6.2 Estimated Effort

| Phase | Estimated Effort |
|---|---|
| Phase 1 — Setup | 2–3 hours |
| Phase 2 — Backend | 6–8 hours |
| Phase 3 — Frontend | 4–5 hours |
| Phase 4 — Integration | 3–4 hours |
| Phase 5 — Polish | 2–3 hours |
| **Total** | **~17–23 hours** |

### 6.3 Dependencies

```
Phase 1 ──► Phase 2 ──► Phase 3 ──► Phase 4 ──► Phase 5
              │                         ▲
              └─────────────────────────┘
          Backend must be complete before
          end-to-end integration can begin
```

| Dependency | Notes |
|---|---|
| Phase 2 before Phase 3 | Frontend templates require route URLs and context variable names to be finalised |
| Phase 2 before Phase 4 | Integration testing requires working backend endpoints |
| Phase 3 before Phase 4 | Integration testing requires rendered HTML pages |
| SQLite file exists | `bank.db` must be initialised with seed data before any login can be tested |

---

*End of Implementation Plan — Banking Web Application v1.0*
