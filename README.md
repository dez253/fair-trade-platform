# Digital Platform for Fair Trade and Farmer Cooperative Support in Uganda

A Django-based web platform that connects **farmers**, **agricultural produce buyers**,
**cooperative officers** and **system administrators** in Mukono District, Uganda for
transparent, fair and accountable agricultural trade.

**Academic project** — Bachelor of Science in Information Technology.

---

## Modules

| # | Module | App | Status |
|---|--------|-----|--------|
| 1 | Authentication and User Management | `accounts` | Phase 2 |
| 2 | Farmer and Cooperative Management | `cooperatives`, `farmers` | Phase 3 |
| 3 | Commodity Management | `commodities` | Phase 3 |
| 4 | Produce Marketplace | `marketplace` | Phase 3 |
| 5 | Market Price Information | `pricing` | Phase 4 |
| 6 | Commodity Price Prediction | `pricing` | Phase 4 |
| 7 | Fair-Trade Scoring | `fairtrade` | Phase 4 |
| 8 | QR Code Produce Traceability | `traceability` | Phase 6 |
| 9 | Order Management | `orders` | Phase 5 |
| 10 | Contract Management | `contracts` | Phase 5 |
| 11 | Delivery Tracking | `deliveries` | Phase 5 |
| 12 | Payment Management | `payments` | Phase 5 |
| 13 | Dispute Management | `disputes` | Phase 6 |
| 14 | Reviews and Reputation | `reviews` | Phase 6 |
| 15 | Notifications | `notifications` | Phase 6 |
| 16 | Reports and Analytics | `reports` | Phase 7 |

---

## Technology Stack

- **Backend:** Python 3.14, Django 5.2 (LTS)
- **Database:** PostgreSQL 18
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Django Templates, Chart.js
- **ML/Data:** pandas, scikit-learn
- **Other:** Pillow, qrcode, ReportLab, psycopg 3

---

## Installation and Setup

### 1. System requirements

```bash
# Ubuntu / WSL
sudo apt update
sudo apt install -y python3.14-venv python3-pip postgresql postgresql-contrib libpq-dev
sudo service postgresql start
```

### 2. Create the database

```bash
sudo -u postgres psql -c "CREATE ROLE fair_trade_user WITH LOGIN PASSWORD 'your_password' CREATEDB;"
sudo -u postgres psql -c "CREATE DATABASE fair_trade_db OWNER fair_trade_user;"
```

### 3. Configure environment variables

```bash
cp .env.example .env
# Edit .env and set SECRET_KEY and POSTGRES_PASSWORD
```

**Never commit `.env` or hardcode secrets in source code.**

### 4. Create the virtual environment and install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 5. Run migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

### 7. Run the development server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser.

---

## Running Tests

```bash
python manage.py test
```

---

## Project Structure

```
fair_trade_platform/
    manage.py
    config/            # Settings, root URLs, WSGI/ASGI
    accounts/          # Module 1: custom User, roles, authentication
    cooperatives/      # Module 2: cooperatives, officers, membership
    farmers/           # Module 2: farmer profiles
    commodities/       # Module 3: crops, units, categories
    marketplace/       # Module 4: produce listings, search
    pricing/           # Modules 5-6: price records, prediction
    fairtrade/         # Module 7: fairness scoring
    traceability/      # Module 8: batch numbers, QR codes
    orders/            # Module 9
    contracts/         # Module 10
    deliveries/        # Module 11
    payments/          # Module 12
    disputes/          # Module 13
    reviews/           # Module 14
    notifications/     # Module 15
    reports/           # Module 16
    templates/         # Django templates
    static/            # CSS, JS, images
    media/             # User uploads
    requirements.txt
    .env.example
    README.md
```

---

## Deployment (Production Checklist)

1. Set `DEBUG=False` in `.env`
2. Set a strong, unique `SECRET_KEY`
3. Set `ALLOWED_HOSTS` to your domain
4. Set `CSRF_TRUSTED_ORIGINS` to `https://yourdomain.com`
5. Run `python manage.py collectstatic`
6. Run `python manage.py migrate`
7. Serve with Gunicorn behind Nginx
8. Enable HTTPS (Let's Encrypt)
9. PostgreSQL: create a dedicated non-superuser role with a strong password
10. Run `python manage.py check --deploy` and fix any warnings

---

## Important Notes

- **Market prices** are records entered by authorised users, clearly labelled as
  verified, manually entered or historical. The system does not invent live prices.
- **Price predictions** are estimates generated from historical data, never
  guaranteed prices. Insufficient data is reported honestly.
- **Digital signatures** record acceptance identity and timestamp; the system does
  not claim they are automatically legally binding.
- **Payments** are recorded and verified manually; no payment gateway is integrated.
