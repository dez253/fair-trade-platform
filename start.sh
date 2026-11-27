#!/usr/bin/env bash
# ---------------------------------------------------------------
# FairTradeUG — start the website
# Usage:  ./start.sh
# ---------------------------------------------------------------
set -e
cd "$(dirname "$0")"

if [ ! -x ./venv/bin/python ]; then
    echo "ERROR: virtual environment not found at ./venv"
    echo "Create it with:  python3 -m venv venv && ./venv/bin/pip install -r requirements.txt"
    exit 1
fi

echo "Applying database migrations..."
if ! ./venv/bin/python manage.py migrate --noinput; then
    echo ""
    echo "ERROR: could not reach the database."
    echo "Make sure PostgreSQL is running, then try again."
    exit 1
fi

echo ""
echo "=============================================="
echo "  FairTradeUG is starting..."
echo "  Open:  http://127.0.0.1:8000/"
echo ""
echo "  Demo logins (password: FairTradeUG-demo)"
echo "    Farmer : grace_nakato"
echo "    Buyer  : buyer_kampala"
echo "    Officer: officer_mukono"
echo "    Admin  : admin_ftug (FairTradeUG-demo-admin)"
echo "=============================================="
echo "Press Ctrl+C to stop the server."
echo ""

./venv/bin/python manage.py runserver 127.0.0.1:8000
