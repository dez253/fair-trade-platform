# Digital Platform for Fair Trade and Farmer Cooperative Support in Uganda

A Django-based web platform that connects **farmers**, **agricultural produce buyers**,
**cooperative officers** and **system administrators** in Uganda for transparent, fair
and accountable agricultural trade.

**Academic project** — Bachelor of Science in Information Technology.

---

## Modules

The 16 project modules map onto the Django apps below. Roles (Farmer, Buyer,
Cooperative Officer, Admin) are enforced **server-side** on every view — hiding a
button is never the only control.

| # | Module | App(s) | Phase |
|---|--------|--------|-------|
| 1 | Authentication and User Management | `accounts` | 2 |
| 2 | Farmer and Cooperative Management | `farmers`, `cooperatives` | 3 |
| 3 | Commodity Management | `commodities` | 3 |
| 4 | Produce Marketplace | `marketplace` | 3 |
| 5 | Market Price Information | `market_intel` | 4 |
| 6 | Commodity Price Prediction | `market_intel` | 4 |
| 7 | Fair-Trade Scoring | `market_intel` | 4 |
| 8 | QR Code Produce Traceability | `traceability` | 6 |
| 9 | Order Management | `orders` | 5 |
| 10 | Contract Management | `orders` + `reports` (PDF) | 5 / 7 |
| 11 | Delivery Tracking | `orders` | 5 |
| 12 | Payment Management | `orders` | 5 |
| 13 | Dispute Management | `disputes` | 8 |
| 14 | Reviews and Reputation | `reviews` | 8 |
| 15 | Notifications | `notifications` | 7 |
| 16 | Reports and Analytics | `reports` | 7 |

Phase 8 also added production hardening: login throttling, safe `?next=`
redirects, env-driven email, WhiteNoise static serving and a Gunicorn config.

---

## Technology Stack

- **Backend:** Python 3.14, Django 5.2 (LTS)
- **Database:** PostgreSQL 18
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Django Templates, Chart.js
- **ML/Data:** pandas, scikit-learn, numpy (imported lazily)
- **Other:** Pillow, qrcode, ReportLab, psycopg 3, gunicorn, whitenoise

All versions are pinned in `requirements.txt`.

---

## Quickstart

### 1. System requirements

```bash
# Ubuntu / WSL
sudo apt update
sudo apt install -y python3.14-venv python3-pip postgresql postgresql-contrib libpq-dev
sudo service postgresql start
```

(On a Windows host with PostgreSQL running as a service, point
`POSTGRES_HOST` in `.env` at that server's address instead.)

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

**Never commit `.env` or hardcode secrets in source code.** `.env.example`
documents every supported key (Django, PostgreSQL, email, Gunicorn).

### 4. Create the virtual environment and install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 5. Run migrations and create an administrator

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 6. (Optional) Load demo data

```bash
python manage.py seed_demo           # idempotent — safe to re-run
python manage.py seed_demo --clear   # wipe demo records first
```

Seeds 17 listings, 148 price records, 10 forecasts, 5 demo orders across the
order lifecycle, 3 traceability batches with QR codes, notifications, 2 reviews
and 1 resolved dispute.

### 7. Run the development server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser.

---

## Demo Accounts

Created by `seed_demo`. **All demo accounts share the password
`FairTradeUG-demo`** (printed by the command). Emails end in
`@demo.ftug.test`.

| Role | Usernames |
|------|-----------|
| Farmer | `grace_nakato`, `peter_muwonge`, `sarah_nabirye`, `john_okello`, `mary_auma`, `david_kiggundu`, `esther_namutebi`, `samuel_ssekandi` |
| Buyer | `buyer_kampala` |
| Cooperative Officer | `officer_mukono`, `officer_kiira`, `officer_kayunga`, `officer_masaka`, `officer_luwero` |
| Admin (superuser) | `admin_ftug` — password `FairTradeUG-demo-admin` |

Demo orders: `DEMO-ORD-001` … `DEMO-ORD-005` (pending, accepted, completed,
declined, cancelled). Traceability batches: `demo-trace-001/002/003`.

---

## Running Tests

```bash
python manage.py test
```

**524 tests**, covering all 8 phases: role matrices (404 for outsiders, 403
for wrong-role participants), order state machines and stock accounting,
fair-trade scoring, traceability token privacy, notification idempotency,
PDF contract content, review/dispute rules, login throttling and the
open-redirect guard. Sample data in tests is realistic but fictional.

> Single run takes ~17 minutes against PostgreSQL. A killed run can leave a
> stale `test_fair_trade_db` behind — drop it before re-running.

---

## Project Structure

```
fair_trade_platform/
    manage.py
    config/            # Settings, root URLs, form utilities, WSGI/ASGI
    accounts/          # Module 1: custom User, roles, auth, login throttling
    cooperatives/      # Module 2: cooperatives, officers, membership
    farmers/           # Module 2: farmer profiles
    commodities/       # Module 3: crops, units, categories
    marketplace/       # Module 4: produce listings, search, seed_demo
    market_intel/      # Modules 5-7: price records, forecasting, scoring
    orders/            # Modules 9, 10, 11, 12: orders, payments, deliveries
    traceability/      # Module 8: batch numbers, QR codes, event chain
    disputes/          # Module 13
    reviews/           # Module 14
    notifications/     # Module 15
    reports/           # Module 16 + contract PDFs
    templates/         # Django templates
    static/            # CSS, JS, images
    media/             # User uploads
    gunicorn.conf.py
    requirements.txt
    .env.example
    README.md
```

---

## Deployment (Production Checklist)

1. Set `DEBUG=False` in `.env`
2. Set a strong, unique `SECRET_KEY`
3. Set `ALLOWED_HOSTS` to your domain and `CSRF_TRUSTED_ORIGINS` to its
   `https://` URL
4. Set `SECURE_SSL_REDIRECT=True` / `SECURE_HSTS_SECONDS` (already in
   `.env.example`)
5. Configure real SMTP in `EMAIL_HOST*` — with `EMAIL_HOST` empty the app
   falls back to the console backend (safe for dev, not for production)
6. `python manage.py migrate`
7. `python manage.py collectstatic` — WhiteNoise serves static files when
   `DEBUG=False` (no web-server alias required)
8. Serve with Gunicorn behind Nginx: `gunicorn -c gunicorn.conf.py config.wsgi`
   (bind/workers/threads come from `GUNICORN_*` env vars)
9. Enable HTTPS (Let's Encrypt)
10. PostgreSQL: dedicated non-superuser role with a strong password
11. `python manage.py check --deploy` and fix any warnings

**Security notes built into the code:**

- Login is throttled: 5 failed attempts per identifier + IP address within
  15 minutes returns HTTP 429 for 15 minutes (stored in the database; the
  deliberately *not* spoofable client address is used, not
  `X-Forwarded-For`).
- `?next=` login redirects are validated with
  `url_has_allowed_host_and_scheme` — no open redirects.
- Secrets come only from the environment; nothing sensitive is committed.

---

## Important Notes

- **Market prices** are records entered by authorised users, clearly labelled
  as verified, manually entered or historical. The system does not invent
  live prices; all money is displayed in UGX.
- **Price predictions** are estimates generated from historical data, never
  guaranteed prices. Insufficient data is reported honestly.
- **Fair-trade scoring** is an explicit, documented formula (price 40,
  grade 20, cooperative 15, completeness 15, freshness 10) with published
  bands — not a black box.
- **Traceability** public pages (`/trace/<token>/`) never expose prices,
  buyer identities or order numbers.
- **Digital signatures** record acceptance identity and timestamp; the
  system does not claim they are automatically legally binding.
- **Payments** are recorded and verified manually; no payment gateway is
  integrated.
- **Dates** display as dd/mm/yyyy in the Africa/Kampala timezone.
