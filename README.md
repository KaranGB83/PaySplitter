# PaySplitter

PaySplitter is a Django-based expense sharing application designed to help groups manage shared costs, track payments, communicate in-app, and use AI-assisted parsing for receipts.

## Key Features

- User authentication with JWT-based API and a React-powered SPA login/register page
- Group expense tracking with share splitting and activity history
- In-app messaging for chat and coordination
- AI parsing support for extracting expense data from receipts or text
- Modern UI using Bootstrap 5, React, and custom CSS variables

## Architecture Overview

The project is organized as a multi-app Django backend with a shared template layer:

- `accounts`: authentication, user management, JWT login/logout, and profile APIs
- `expenses`: expense groups, transactions, split calculations, and expense APIs
- `messenger`: real-time or asynchronous chat and messaging interfaces
- `aibot`: AI parsing and assistant features for expense data processing
- `PaySplitter`: Django project settings, URL routing, templates, and static configuration

## Getting Started

### Prerequisites

- Python 3.12
- PostgreSQL (or compatible database)
- `pip` or other Python package manager

### Setup

```bash
cd /home/karangb/projects/unicoI/PaySplitter
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

If `requirements.txt` is missing, install the core dependencies manually:

```bash
pip install django djangorestframework djangorestframework-simplejwt corsheaders psycopg2-binary
```

### Environment

Set environment variables for database and security before running:

```bash
export DJANGO_SECRET_KEY="your-secret-key"
export DEBUG=True
export DB_NAME=paysplitter
export DB_USER=postgres
export DB_PASSWORD=postgres
export DB_HOST=localhost
export DB_PORT=5432
```

### Database and Migrations

```bash
python3 manage.py migrate
python3 manage.py createsuperuser
```

### Run Development Server

```bash
python3 manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

## Project Structure

- `PaySplitter/`: Django project root and settings
- `accounts/`: auth, login/register, user profile, templates
- `expenses/`: expense management APIs and views
- `messenger/`: messaging APIs and pages
- `aibot/`: AI assistant and parsing API
- `templates/`: shared base template used by app pages

## Notes

- The project currently uses a client-side React SPA pattern inside Django templates with Babel for development.
- `PaySplitter/settings.py` configures both `BASE_DIR / 'templates'` and `BASE_DIR / 'PaySplitter' / 'templates'` for template discovery.
- Use a production-ready WSGI/ASGI server and secure secret management for deployment.
