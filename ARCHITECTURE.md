# PaySplitter Architecture

## Overview

PaySplitter is built as a Django monolith with a modular app structure. Each app handles a specific domain while sharing a common frontend template system and backend settings.

## Application Layers

### Presentation Layer

- `PaySplitter/PaySplitter/templates/base.html`
  - Provides the main page shell, global styles, and shared JavaScript utilities
  - Loads React, ReactDOM, Babel, and Bootstrap from CDNs
- App-specific templates live under each app's `templates/<app>/` directory
  - e.g. `accounts/templates/accounts/index.html`
  - These templates often extend `base.html` and mount a React component inside a DOM root

### Backend/API Layer

- Django views and DRF API views provide both page rendering and JSON endpoints
- `@api_view` and `permission_classes` are used to protect APIs with JWT and auth policies
- Common endpoints include:
  - `accounts/register/`
  - `accounts/login/`
  - `accounts/logout/`
  - `accounts/profile/`
  - `expenses/*`
  - `messenger/*`
  - `aibot/*`

## Core Apps

### `accounts`

- Custom user model configured via `AUTH_USER_MODEL`
- Handles registration, login, logout, and profile management
- Renders a React-based account SPA from `accounts/index.html`
- Uses JWT authentication for API requests

### `expenses`

- Manages groups and expense sharing logic
- Likely includes models for groups, transactions, split details, and payments
- Exposes API endpoints consumed by the JavaScript frontend

### `messenger`

- Supports chat or messaging functionality
- Provides views and templates for the messaging UI
- Integrates with the shared navbar and authentication state

### `aibot`

- Offers AI-powered parsing or assistant capabilities
- Connects to external AI services via configured keys and model settings
- Designed for tasks such as receipt parsing, expense extraction, or smart suggestions

## Template Resolution

- `TEMPLATES['DIRS']` includes both:
  - `BASE_DIR / 'templates'`
  - `BASE_DIR / 'PaySplitter' / 'templates'`
- `APP_DIRS=True` allows Django to load templates from app directories automatically

## Authentication and Security

- Uses `django.contrib.auth` with a custom user model
- Uses JWT authentication through `rest_framework_simplejwt`
- CSRF tokens are extracted from cookies in client-side JS and sent with each POST
- CORS is enabled for frontend origins such as `http://localhost:3000`

## Frontend Pattern

- Pages are rendered by Django templates and then hydrated with React
- `base.html` provides a shared UI shell and JavaScript helper library under `window.PS`
- Components are built with inline JSX and compiled at runtime via Babel in development

## Deployment Considerations

- For production, replace the development Babel/React CDN pattern with a static frontend build
- Use a production WSGI/ASGI server such as Gunicorn or Daphne
- Secure environment variables and database credentials outside source control
- Collect static files with `python3 manage.py collectstatic`
