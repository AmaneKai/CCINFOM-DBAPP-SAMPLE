# CCINFOM DB App Sample Hotel Management System

This repository contains a sample Django hotel management app that uses MySQL.
The app shows one complete pattern for a CCINFOM database project.
It combines core records, multi-table transactions, and monthly reports with PDF export.

You do not need prior Python or web experience to follow this guide.
Follow each numbered step in order.
Run one command at a time.
Apply this pattern to your own group topic instead of copying the hotel topic.

## Table of contents

- [Concepts before you start](#concepts-before-you-start)
- [Stack](#stack)
- [Why this stack](#why-this-stack)
- [Project structure](#project-structure)
- [Database schema](#database-schema)
- [Business rules](#business-rules)
- [Setup and installation](#setup-and-installation)
- [Run the app](#run-the-app)
- [Features](#features)
- [Proposal guidelines mapping](#proposal-guidelines-mapping)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)

## Concepts before you start

Read these terms before you run the setup commands.

- **Python**: Python is the programming language for this app. Install Python 3.12 or newer on your computer first.
- **Django**: Django is a Python web framework that provides routing, forms, database tools, and an admin panel.
- **MySQL and MariaDB**: MySQL and MariaDB store the app tables on disk. Both database servers use compatible SQL commands.
- **uv**: `uv` is a Python package manager that installs dependencies and manages your virtual environment.
- **Virtual environment**: A virtual environment is an isolated folder that holds Python packages for one project.
- **Environment file (`.env`)**: A `.env` file stores local settings, such as your database password, outside your Git history.
- **Migration**: A migration is a Python file that tells Django how to create or change database tables.
- **Terminal**: The terminal is the text window where you type commands and read command output.

## Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 or newer |
| Web framework | Django 6.0 |
| Database | MySQL or MariaDB |
| Database driver | `PyMySQL` |
| Environment config | `.env` file via `python-dotenv` |
| Admin panel | Django Admin with `django-unfold` |
| Custom pages | Django templates and Bootstrap 5 |
| In-browser charts | Chart.js |
| Browser PDF export | `html2pdf.js` |
| Package manager | `uv` |

## Why this stack

Django Admin with `django-unfold` builds full record management pages without custom frontend code.
The CCINFOM rubric grades database design and data accuracy more than hand-coded admin forms.
Django reads `models.py` and creates add, edit, delete, search, and filter pages automatically.
The `django-unfold` theme gives Django Admin a clean layout with minimal configuration.

MySQL or MariaDB meets the course database requirement.
`PyMySQL` connects Django to MySQL with pure Python code.
You do not need C compilers or native MySQL headers to install `PyMySQL`.

`uv` keeps Python versions and package versions identical across every teammate's computer.
One `uv sync` command creates the virtual environment and installs every package in `uv.lock`.

Bootstrap 5 styles the custom transaction and report pages quickly.
Multi-step booking flows and monthly reports need custom pages beyond Django Admin.

Chart.js and `html2pdf.js` keep charts and PDF exports inside the browser.
Chart.js draws interactive monthly trend charts directly on each report page.
`html2pdf.js` exports the report section, including the chart and peso sign, to a PDF file.

## Project structure

Read `hotel_system/hotel/models.py` first to understand the entire app.
Every view, form, admin page, and report reads or writes the five models in that file.

```text
hotel_system/
├── hotel/
│   ├── migrations/              Django database migration files
│   ├── static/
│   │   ├── css/
│   │   │   └── custom.css       Layout, card, and booking status badge styles
│   │   └── js/
│   │       └── reports.js       Chart.js line chart and html2pdf.js export helpers
│   ├── templates/
│   │   ├── base.html            Shared sidebar layout and status messages
│   │   ├── check_out.html       Final bill confirmation page before check-out
│   │   ├── create_booking.html  New booking form page
│   │   ├── dashboard.html       Live metrics and recent bookings table
│   │   └── report.html          Shared occupancy and revenue report template
│   ├── admin.py                 Registers all five models with django-unfold
│   ├── forms.py                 Booking validation and date overlap checks
│   ├── models.py                Five database tables and domain methods
│   ├── reporting.py             Occupancy and revenue report queries
│   ├── tests.py                 Automated tests for models, forms, views, and reports
│   └── views.py                 Dashboard, transaction, and report views
├── hotel_system/
│   ├── __init__.py              Configures PyMySQL as the MySQL driver
│   ├── settings.py              Reads settings from .env with local defaults
│   └── urls.py                  Routes for Django Admin and the hotel app
├── .env.example                 Template for local environment variables
├── manage.py                    Django command runner
├── pyproject.toml               Project metadata and dependency list
├── seed_data.sql                Sample SQL data for all five tables
└── uv.lock                      Locked package versions for uv
```

## Database schema

The database contains five tables in Third Normal Form (3NF).
Third Normal Form means each non-key column depends only on the table's primary key.
A primary key (PK) uniquely identifies each row in a table.
A foreign key (FK) links a row in one table to a primary key in another table.

- **RoomType**: This table stores `type_code` (PK), `type_name`, and `base_rate`.
- **Room**: This table stores `room_number` (PK), `room_type_id` (FK), `floor`, and `status`.
- **Guest**: This table stores `guest_id` (PK), `last_name`, `first_name`, and `contact_number`.
- **Staff**: This table stores `staff_id` (PK), `last_name`, `first_name`, and `position`.
- **Booking**: This table stores `booking_id` (PK), `guest_id` (FK), `room_id` (FK), `staff_id` (FK, nullable), `check_in_date`, `check_out_date`, `booked_rate`, and `status`.

Valid `Room.status` values include `available`, `occupied`, and `reserved`.
Valid `Booking.status` values include `reserved`, `checked-in`, `completed`, and `cancelled`.

### Entity-relationship diagram

```mermaid
erDiagram
    ROOMTYPE ||--o{ ROOM : "categorizes"
    ROOM ||--o{ BOOKING : "is booked in"
    GUEST ||--o{ BOOKING : "makes"
    STAFF |o--o{ BOOKING : "handles"

    ROOMTYPE {
        string type_code PK
        string type_name
        decimal base_rate
    }
    ROOM {
        string room_number PK
        string room_type_id FK
        int floor
        string status
    }
    GUEST {
        int guest_id PK
        string last_name
        string first_name
        string contact_number
    }
    STAFF {
        int staff_id PK
        string last_name
        string first_name
        string position
    }
    BOOKING {
        int booking_id PK
        int guest_id FK
        string room_id FK
        int staff_id FK "nullable"
        date check_in_date
        date check_out_date
        decimal booked_rate
        string status
    }
```

In this diagram, `||` means exactly one.
The symbol `o{` means zero or many, and `|o` means zero or one.
One `RoomType` categorizes zero or many `Room` rows.
Each `Room` belongs to one `RoomType`.
One `Staff` member handles zero or many `Booking` rows, while a `Booking` may have no staff member.

Django protects related data with explicit delete rules in `models.py`.
Deleting a `Staff` record sets `Booking.staff` to `NULL` so past booking records stay intact.
Deleting a `RoomType` fails when any `Room` still references that `RoomType`.
Deleting a `Guest` or `Room` also deletes its related `Booking` rows.

### Schema design notes

`RoomType` stores `base_rate` instead of `Room` to keep 3NF intact.
If `Room` stored `base_rate`, every room of the same room type would repeat that price.
Updating one `RoomType.base_rate` updates the current price for every room of that room type.

Storing `booked_rate` on `Booking` protects past revenue reports without breaking 3NF.
`RoomType.base_rate` stores the current nightly price of a room type.
`Booking.booked_rate` stores the agreed nightly price when staff create the booking.
Those two columns record two different facts rather than duplicate copies of one fact.
When staff update `RoomType.base_rate` later, past bookings keep their original `booked_rate`.
Revenue reports calculate totals from `booked_rate` and `nights`, so past reports never change.

`Booking` serves as the transaction table linking `Guest`, `Room`, and `Staff`.
Separating core records from transaction rows matches the CCINFOM project guidelines.

## Business rules

The app enforces these rules across models, forms, views, and reports:

- Check-out date must fall after check-in date on every new booking.
- A new booking cannot overlap an existing `reserved` or `checked-in` booking for the same room.
- Adjacent stays on the same room succeed when one booking checks out as another checks in.
- Saving a new booking copies `RoomType.base_rate` into `Booking.booked_rate` when `booked_rate` has no value.
- Updating `RoomType.base_rate` never changes `Booking.booked_rate` on existing bookings.
- Creating a booking sets an `available` room to `reserved` and leaves an `occupied` room as `occupied`.
- Staff can check in a booking only when its status is `reserved`.
- Checking in a booking sets the booking status to `checked-in` and sets the room status to `occupied`.
- Staff can check out a booking only when its status is `checked-in`.
- Checking out a booking sets the booking status to `completed`.
- Checking out sets the room status to `reserved` if another `reserved` booking exists for that room.
- Checking out sets the room status to `available` if no other `reserved` booking exists for that room.
- Staff can cancel a booking only when its status is `reserved`.
- Cancelling a booking sets the booking status to `cancelled`.
- Cancelling leaves an `occupied` room as `occupied`.
- Cancelling sets a non-occupied room to `reserved` if another `reserved` booking exists.
- Otherwise cancelling sets a non-occupied room to `available`.
- Booking creation, check-in, check-out, and cancellation writes run inside atomic transactions.
- An atomic transaction saves all related database updates together or undoes all of them on failure.
- The app displays status messages on every page after allowed or blocked booking actions.
- Dashboard metrics and monthly reports exclude `cancelled` bookings.
- Dashboard available room counts include only rooms whose status is `available`.
- Occupancy reports divide booked room-nights in each month by total rooms times days in that month.
- Occupancy reports count only the nights of each booking that fall inside each month.

## Setup and installation

Complete these steps in order from your terminal.

1. Install Python 3.12 or newer from [python.org](https://www.python.org) or your system package manager.

   ```bash
   python3 --version
   ```

2. Install `uv` by following the official guide at [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/).

   ```bash
   uv --version
   ```

3. Install MySQL Community Server from [mysql.com](https://dev.mysql.com) or MariaDB from [mariadb.org](https://mariadb.org).

   Start the database service after installation finishes.
   Install MySQL Workbench or DBeaver if you want a visual table viewer.

4. Log into MySQL or MariaDB and create the `hotel_db` database and user.

   ```bash
   mysql -u root -p
   ```

   Run these SQL statements at the MySQL prompt and replace `yourpassword` with your own password:

   ```sql
   CREATE DATABASE hotel_db;
   CREATE USER 'hoteluser'@'localhost' IDENTIFIED BY 'yourpassword';
   GRANT ALL PRIVILEGES ON hotel_db.* TO 'hoteluser'@'localhost';
   FLUSH PRIVILEGES;
   EXIT;
   ```

5. Clone this repository and move into the `hotel_system` folder.

   ```bash
   git clone https://github.com/AmaneKai/CCINFOM-DBAPP-SAMPLE.git
   cd CCINFOM-DBAPP-SAMPLE/hotel_system
   ```

6. Sync dependencies with `uv` to create `.venv` and install all packages from `uv.lock`.

   ```bash
   uv sync
   ```

Warning: Never commit your `.env` file to Git because it stores your local database password.

7. Copy `.env.example` to `.env` and update `DB_PASSWORD` to match step 4.

   ```bash
   cp .env.example .env
   ```

   Edit `.env` so it contains your local settings:

   ```dotenv
   DJANGO_SECRET_KEY=pick-any-long-random-string-here
   DJANGO_DEBUG=True
   DJANGO_ALLOWED_HOSTS=

   DB_ENGINE=django.db.backends.mysql
   DB_NAME=hotel_db
   DB_USER=hoteluser
   DB_PASSWORD=yourpassword
   DB_HOST=127.0.0.1
   DB_PORT=3306
   ```

   Django reads `.env` on startup.
   Django uses safe local defaults if `.env` omits a variable.

8. Apply Django migrations to create all database tables inside `hotel_db`.

   ```bash
   uv run python manage.py migrate
   ```

9. Create an admin user so you can sign in to `/admin/`.

   ```bash
   uv run python manage.py createsuperuser
   ```

Warning: Run `seed_data.sql` only after migrations finish, because the script empties and refills all five tables.

10. Load the sample records from `seed_data.sql` into `hotel_db`.

    ```bash
    mysql -u hoteluser -p hotel_db < seed_data.sql
    ```

## Run the app

Follow these steps each time you want to open the app locally.

1. Move into the `hotel_system` folder.

   ```bash
   cd hotel_system
   ```

2. Start the Django development server through `uv`.

   ```bash
   uv run python manage.py runserver
   ```

3. Open `http://127.0.0.1:8000/` in your web browser.

   Visit these pages to test every feature:

   - Open `http://127.0.0.1:8000/` to view the dashboard and recent bookings.
   - Open `http://127.0.0.1:8000/admin/` to manage records in Django Admin.
   - Open `http://127.0.0.1:8000/booking/new/` to create a new booking.
   - Open `http://127.0.0.1:8000/reports/occupancy/` to view the monthly occupancy report and export a PDF.
   - Open `http://127.0.0.1:8000/reports/revenue/` to view the monthly revenue report and export a PDF.

4. Press `Ctrl+C` in the terminal to stop the server.

### Run the automated tests

Run the test suite with a temporary SQLite database in memory so tests do not touch `hotel_db`.

1. Run the Django test runner from the `hotel_system` folder.

   ```bash
   DB_ENGINE=django.db.backends.sqlite3 DB_NAME=:memory: uv run python manage.py test
   ```

2. Verify that all model changes have matching migration files.

   ```bash
   DB_ENGINE=django.db.backends.sqlite3 DB_NAME=:memory: uv run python manage.py makemigrations --check --dry-run
   ```

## Features

**Records management (Django Admin with `django-unfold`)**:
- Manage `RoomType`, `Room`, `Guest`, `Staff`, and `Booking` records with add, edit, delete, and list pages.
- Filter `Room` by status and room type, filter `Booking` by status, and search `Guest` by name.
- View related `Booking` rows inside each `Room` detail page.

**Transactions**:
- Create a booking with date range and overlap validation.
- Check in a `reserved` booking with one click from the dashboard.
- Cancel a `reserved` booking with one click from the dashboard.
- Review the final bill on `check_out.html` before confirming check-out.

**Reports**:
- View monthly occupancy rates, booking counts, and month-over-month changes by year.
- View monthly revenue, booking counts, month-over-month growth, and year-over-year growth by year.
- Download either report as a PDF directly in the browser with `html2pdf.js`.

**Dashboard**:
- Track live occupancy rate, month-to-date revenue, average stay length, and available rooms.
- Review recent bookings with status badges and action buttons.

## Proposal guidelines mapping

| Guideline requirement | Where it lives in this app |
|---|---|
| Two or more core tables with add, edit, delete, and list pages | `RoomType`, `Room`, `Guest`, and `Staff` in Django Admin |
| View record with related records | `RoomAdmin` shows related `Booking` rows inside each `Room` page |
| Two or more multi-table transactions | Create booking, Check in, Check out, and Cancel booking |
| Two or more time-filtered reports | Monthly Occupancy report and Revenue report with year selector |
| Minimum 10 records per table | `seed_data.sql` loads 10 room types, 10 rooms, 20 guests, 10 staff, and 65 bookings |
| Three-tier architecture | Templates and Admin, Views and Reporting, and Models with MySQL |

## Troubleshooting

**Database connection fails with `OperationalError`**:
Start your MySQL or MariaDB service and verify your `.env` credentials.
Check that `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` match step 4.

**`AttributeError: module 'hotel.views' has no attribute '...'`**:
Fix the misspelled view name in `hotel_system/urls.py` or `hotel/views.py`.
Define every function from `hotel_system/urls.py` with the exact same name in `hotel/views.py`.

**Charts or reports show zero values**:
Select `2025` or `2026` in the year dropdown or add more rows to `seed_data.sql`.
The sample bookings only span January 2025 through July 2026.

**The browser cannot reach `http://127.0.0.1:8000/`**:
Check the terminal window to see if `runserver` stopped with an error.
Read the bottom lines of the error output to find the file and line number.

## Known limitations

- `seed_data.sql` contains bookings only from January 2025 through July 2026. Later months show zero occupancy and zero revenue.
- This repository is a solo sample app. Assign tables, transactions, and reports across your group to match your proposal.
