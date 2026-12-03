# HealthCare+ Hospital Management System

A complete, responsive Hospital Management System web application built with **HTML, CSS, JavaScript**, **Python Flask**, and **MySQL**, featuring a modern **blue, white, and light cyan** clinical theme.

## Features

- **Authentication & Security**: Modern login page with client/server validation, password visibility toggle, MySQL-backed `users` table (`werkzeug.security` password hashing), and route protection.
- **Responsive Hospital Dashboard**: Real-time statistics from MySQL (total patients, total doctors, total/upcoming/completed appointments), quick actions, recent appointments, recent patients, and doctors overview, plus a mobile drawer navigation menu.
- **Patient Management (CRUD)**: Add, View (modal), Edit (modal), Delete, live search, and gender filter with full form validation.
- **Doctor Management (CRUD)**: Add, View (modal), Edit (modal), Delete, live search, and specialization filter with full form validation.
- **Appointment Booking & Management**: Book appointments between registered patients and doctors, prevent past-date bookings and doctor double-booking conflicts, View details, Edit/Reschedule, mark visits Completed, Delete, and filter by status or keyword.

## Project Structure

```text
HOSPITAL MANAGMENT/
├── app.py                  # Flask application, authentication, routes & validation
├── database.py             # MySQL connection helper & auto-initialization/migration
├── schema.sql              # Complete MySQL database & table creation SQL
├── requirements.txt        # Python dependencies
├── README.md               # Local setup & run instructions
├── static/
│   ├── style.css           # Modern blue, white & light cyan hospital theme
│   └── script.js           # Client-side validation, modals, search & UI interactions
└── templates/
    ├── base.html           # Shared responsive layout & navigation sidebar
    ├── login.html          # Admin login page
    ├── index.html          # Hospital dashboard
    ├── patients.html       # Patient management (Add, View, Edit, Delete)
    ├── doctors.html        # Doctor management (Add, View, Edit, Delete)
    └── appointments.html   # Appointment booking & management
```

## Prerequisites

- Python 3.10+
- MySQL Server 8.0+ (running locally on `localhost:3306`)

## Setup & Run Instructions

### 1. Create the MySQL Database

Open **MySQL Workbench** or **MySQL Shell/CLI** and execute `schema.sql`:

```sql
SOURCE schema.sql;
```

> **Note:** When you start `app.py`, `initialize_database()` in `database.py` also automatically creates the `hospital_management` database, creates any missing tables/columns, and seeds the default administrator user (`admin` / `admin123`).

### 2. Configure MySQL Credentials (if needed)

`database.py` reads connection settings from environment variables and defaults to:

- `MYSQL_HOST`: `localhost`
- `MYSQL_PORT`: `3306`
- `MYSQL_USER`: `root`
- `MYSQL_PASSWORD`: `Sanika@242007` (set your own password via environment variable or directly in `database.py`)
- `MYSQL_DATABASE`: `hospital_management`

Example in PowerShell:

```powershell
$env:MYSQL_PASSWORD = "your_mysql_root_password"
```

### 3. Install Python Dependencies

```powershell
pip install -r requirements.txt
```

### 4. Run the Application

```powershell
python app.py
```

Open your browser and visit:

- **URL:** `http://127.0.0.1:5000`
- **Default Login:** Username `admin` | Password `admin123`
