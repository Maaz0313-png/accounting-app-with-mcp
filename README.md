# LedgerMCP

Multi-company, double-entry accounting web app with remote MCP server.

## Stack
Python 3.13, Django 5.2, inertia-django, React 19/TS, Postgres, Celery/Redis, django-oauth-toolkit, MCP SDK 2.4.

## Setup
```
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

## Tests
```
.venv/bin/python manage.py test
```