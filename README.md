# LedgerMCP

Multi-company, double-entry accounting web app with a remote MCP (Model Context Protocol) server.
Built for AI agents and human users — same service layer, same permissions, both web UI and MCP access.

## Stack

| Layer | Choice |
|-------|--------|
| Language | Python 3.13 |
| Backend | Django 5.2 LTS |
| Bridge | inertia-django 2.x (Inertia v3) |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS |
| Database | PostgreSQL (sqlite3 for local dev) |
| Jobs / cache | Celery + Redis |
| OAuth | django-oauth-toolkit 3.4 (CIMD, PKCE, RFC 8707) |
| MCP | mcp 2.4.x SDK (2026-07-28, Streamable HTTP) |
| Files | S3-compatible storage |

## Quick Start

### 1. Backend

```bash
cd /workspace/app
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver  # http://localhost:8000
```

### 2. Frontend (separate terminal)

```bash
cd /workspace/app/frontend
npm install
npm run dev   # http://localhost:5173
```

The app serves the built Inertia frontend from Django's static files. Build it with `npm run build` in `frontend/`. To use Vite's hot-reload server during development, start it with `npm run dev`, then run Django with `VITE_DEV_SERVER=1`.

### 3. Open the app

- Web UI: http://localhost:8000 (redirects to `/login/` if unauthenticated)
- Login: `/login/`
- Signup: `/signup/`

## Screens (Inertia pages)

| Route | Purpose |
|-------|---------|
| `/` | Dashboard — cash, receivables, payables, net income cards |
| `/accounts/` | Chart of accounts (asset, liability, equity, income, expense) |
| `/journals/` | Manual journals — draft, submitted, approved, posted, reversed |
| `/sales/` | Customers, invoices, credit notes, receipts |
| `/purchases/` | Vendors, bills, debit notes, payments |
| `/banking/` | Cash & bank accounts, statement import, reconciliation |
| `/inventory/` | Products, warehouses, stock moves |
| `/reports/` | Trial balance, P&L, balance sheet |
| `/settings/` | Organization settings |
| `/approvals/` | Pending risky agent actions awaiting human approval |
| `/connected-agents/` | OAuth grants — view and revoke |
| `/audit-log/` | Append-only audit log |

## Live API Endpoints

All API endpoints are under `/api/` and require session authentication + an organization selected in the session.

### Ledger
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/org/` | Current organization + members |
| GET | `/api/accounts/` | Chart of accounts |
| POST | `/api/accounts/create/` | Create account (`code`, `name`, `type`, `parent_id`) |
| POST | `/api/accounts/opening-balances/` | GL-5 opening balances import (`period_id`, `date`, `balances`) |
| GET | `/api/journals/` | Journal list |
| POST | `/api/journals/create/` | Create journal draft (`period_id`, `number`, `date`, `narration`, `lines`) |
| POST | `/api/journals/<id>/post/` | Post journal — enforces balance check + period lock |
| GET | `/api/reports/trial-balance/` | Trial balance (`?to_date=`) |
| GET | `/api/reports/profit-loss/` | P&L (`?from_date=&to_date=`) |
| GET | `/api/reports/balance-sheet/` | Balance sheet (`?to_date=`) |

### Trade (AR / AP)
| Method | Endpoint |
|--------|----------|
| GET/POST | `/api/parties/` | Customers & vendors |
| GET/POST | `/api/invoices/` | Invoices + lines |
| GET/POST | `/api/bills/` | Bills |
| GET/POST | `/api/payments/` | Payments + allocations |
| GET/POST | `/api/tax-codes/` | Tax codes (rates, inclusive/exclusive, withholding) |

### Banking
| Method | Endpoint |
|--------|----------|
| GET/POST | `/api/bank-accounts/` | Cash & bank accounts |
| POST | `/api/bank-accounts/import/` | CSV statement import (`bank_account_id`, `file`) |
| GET | `/api/statements/` | Statement lines |
| GET | `/api/cheques/` | Cheque register |

### Inventory
| Method | Endpoint |
|--------|----------|
| GET/POST | `/api/products/` | Products (SKU, cost method: avg/FIFO, reorder point) |
| GET | `/api/warehouses/` | Warehouses |
| GET/POST | `/api/stock-moves/` | Stock in/out/transfer/adjustment |

### Payroll
| Method | Endpoint |
|--------|----------|
| GET/POST | `/api/payroll/employees/` | Employees |
| GET/POST | `/api/payroll/pay-runs/` | Pay runs |
| GET/POST | `/api/payroll/tax-slabs/` | Editable tax slabs |

### FBR (Pakistan digital invoicing)
| Method | Endpoint |
|--------|----------|
| GET | `/api/fbr/` | Submission history (failed items visible) |
| POST | `/api/fbr/<invoice_id>/submit/` | Queue invoice for FBR submission (sandbox toggle on org) |

## MCP Server (AI Agent Access)

### Endpoint
```
POST /mcp/   (Streamable HTTP, revision 2026-07-28)
```

### Protected Resource Metadata (RFC 9728)
```
GET /.well-known/oauth-protected-resource
```

### OAuth Flow
1. Register an OAuth client via django-oauth-toolkit (`/o/applications/`)
2. Client uses authorization code + PKCE (S256) with `resource` parameter bound to `https://localhost:8000/mcp`
3. User consents on the consent screen (client name, organization, scopes — one org per grant)
4. Client receives access token (15 min lifetime) + rotating refresh token
5. Client calls `https://localhost:8000/mcp/` with `Authorization: Bearer <token>`

### MCP Tools

| Tool | Scope | Description |
|------|-------|-------------|
| `whoami` | read | Authenticated user + organization context |
| `list_permissions` | read | Effective permissions for current token |
| `get_trial_balance` | `acct:read` | Trial balance lines |
| `create_journal_draft` | `acct:draft` | Create a draft journal entry |
| `post_document` | `acct:post` | Post a journal (balance check enforced) |
| `search_accounts` | `acct:read` | Search accounts by name or code |

### Example: tools/list

```bash
curl -X POST https://localhost:8000/mcp/ \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

### Example: create_journal_draft

```bash
curl -X POST https://localhost:8000/mcp/ \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"create_journal_draft","arguments":{"period_id":1,"number":"J-001","date":"2026-01-15","lines":[{"account_id":1,"debit":1000,"credit":0},{"account_id":2,"debit":0,"credit":1000}]}}}'
```

### Safety Controls (MCP)
- Risky actions (post, reverse, send, close, admin) create a pending `ApprovalRequest` — a human must approve in the web app before execution
- Idempotency keys on all writes prevent duplicates on retry
- Optimistic locking via record version prevents silent overwrites
- Org ID comes from the token, never from tool input
- New grants default to `acct:read` + `acct:draft` only
- Agents cannot change passwords, MFA, roles, or transfer ownership

## Security

- MFA (TOTP + backup codes) required for Owner and Admin roles
- Login rate limiting (5/min) + temporary lockout after 5 failures
- Password policy: min 12 chars, no common passwords
- Secure cookies (HTTPOnly, SameSite=Lax, Secure in production)
- SQL injection protection via Django ORM + parameterized queries
- Row-level security pattern: every query scoped to one organization
- Append-only audit log: user, org, action, before/after, IP, source (web/MCP), agent client
- Secrets and sensitive fields redacted in logs

## Testing

```bash
# All tests
.venv/bin/python manage.py test

# Posting rule tests (must pass 100%)
.venv/bin/python manage.py test ledger

# Frontend type check + build
cd frontend
npm run build
```

### Key test coverage
- Unbalanced journals cannot be posted (web, MCP, or direct DB)
- Read-only tokens cannot create anything
- Tokens for one org cannot read another org's data
- Wrong audience token → 401
- Revoking a grant blocks the next call
- Same idempotency key → one record
- Risky agent actions require human approval first
- Trial balance balances; balance sheet equation holds

## Project Structure

```
ledgermcp/        # Django project settings, URLs, Inertia layout
accounts/         # Auth, orgs, RBAC, audit log, API org endpoint
ledger/           # Chart of accounts, fiscal periods, journals, reports
trade/            # Parties, invoices, bills, payments, tax codes
banking/          # Bank accounts, statement import, cheques
inventory/        # Products, warehouses, stock moves
assets/           # Fixed assets, budgets
payroll/          # Employees, pay runs, tax slips, tax slabs
fbr/              # FBR digital invoicing adapter + submissions
common/           # Attachments, approval requests
mcpapp/           # MCP server endpoints + tool implementations
api_urls.py       # All /api/ route wiring
frontend/         # React 19 + Inertia + Vite + Tailwind
```

## Configuration

| Setting | Purpose |
|---------|---------|
| `INERTIA_LAYOUT = 'layout.html'` | Inertia root template |
| `INERTIA_SSR_ENABLED = False` | SSR disabled (client-side rendering) |
| `SESSION_COOKIE_SECURE = True` | Secure session cookies |
| `ALLOWED_HOSTS = ['*', ...]` | Dev-friendly host list |

## Next Steps (Phase 6+)

- Postgres + Redis + Celery (currently sqlite3 for dev)
- Docker + docker-compose for production deployment
- Full OAuth client registration UI
- FBR production adapter (PRAL or licensed integrator)
- Recurring entries, cost centers, cash flow statement
- Multi-currency realized/unrealized gain/loss reporting
- Load testing (500 concurrent users) and security audit