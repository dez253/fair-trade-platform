"""Gunicorn configuration for FairTradeUG.

Start the production server with:

    gunicorn config.wsgi

Gunicorn picks this file up automatically from the working directory,
or explicitly with ``gunicorn -c gunicorn.conf.py config.wsgi``.

All values are environment-driven (see .env.example) so nothing is
hard-coded for a particular machine.
"""
import os

# Where to listen. Bind to a loopback address and put a TLS-terminating
# reverse proxy (nginx/caddy) in front of the app in production.
bind = os.environ.get("GUNICORN_BIND", "127.0.0.1:8000")

# Workers: a common starting point is (2 x CPU cores) + 1.
workers = int(os.environ.get("GUNICORN_WORKERS", "3"))
threads = int(os.environ.get("GUNICORN_THREADS", "2"))

# Requests that take longer than this are killed and retried.
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "60"))
graceful_timeout = 30
keepalive = 5

# Logging: stdout/stderr by default so the process manager can collect it.
accesslog = os.environ.get("GUNICORN_ACCESS_LOG", "-")
errorlog = os.environ.get("GUNICORN_ERROR_LOG", "-")
loglevel = os.environ.get("GUNICORN_LOG_LEVEL", "info")

# Capture worker stdout/stderr and forward application-level errors.
capture_output = True
