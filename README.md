# LedgerMCP

Multi-company, double-entry accounting web app with a remote MCP (Model Context Protocol) server.
Built for AI agents and human users — same service layer, same permissions, both web UI and MCP access.

## Stack

| Layer | Choice |
|-------|--------|
| Language | Python 3.14 |
| Backend | Django 5.2 LTS |
| Bridge | inertia-django 2.x (Inertia v3) |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS |
| Database | PostgreSQL (sqlite3 for local dev) |
| Jobs / cache | Celery + Redis |
| OAuth | django-oauth-toolkit 3.4 (CIMD, PKCE, RFC 8707) |
| MCP | MCP Python SDK 2.4.x (Streamable HTTP) |
| Files | S3-compatible storage |

## Quick Start

### 1. Start the ASGI server

You only need the ASGI server for MCP. It runs Django, OAuth, protected-resource metadata, and the MCP Streamable HTTP transport together:

```bash
.venv/bin/uvicorn ledgermcp.asgi:application --host 0.0.0.0 --port 8000
```

Do not run the Django development server (`manage.py runserver`) for MCP. The MCP server is implemented on the ASGI application and is not served by WSGI.

### 2. Local setup and seed

```bash
cd /workspaces/accounting-app-with-mcp
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
SITE_URL=http://localhost:8000 MCP_RESOURCE_URI=http://localhost:8000/mcp \
  .venv/bin/uvicorn ledgermcp.asgi:application --host 0.0.0.0 --port 8000
```

In GitHub Codespaces, make port 8000 public before connecting a remote MCP client. The app derives `SITE_URL` and `MCP_RESOURCE_URI` from `CODESPACE_NAME` and `GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN`; set `SITE_URL` explicitly if using a custom domain. Run Uvicorn as above because the MCP transport is served by the ASGI application. The MCP client does not need a separate server for the frontend or API.

The repeatable demo seed creates `demo@example.com` with password `DemoPass123!` and the `Demo Company` organization. Run it again to add missing demo records; existing records are preserved.

### 3. Frontend development server (optional)

The separate Vite server is not required for MCP or OAuth. Start it only when developing React files with hot reload:

```bash
cd /workspaces/accounting-app-with-mcp/frontend
npm install
npm run dev   # http://localhost:5173
```

The app serves the built Inertia frontend from Django's static files. Build it with `npm run build` in `frontend/`. To use Vite's hot-reload server during development, start it with `npm run dev`, then run the ASGI server with `VITE_DEV_SERVER=1`.

### 4. Open the app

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

### ChatGPT Connection

1. Make Codespaces port 8000 public and run the ASGI server from the Backend instructions.
2. In ChatGPT, enable Developer mode under Settings → Apps, then add a custom remote MCP connector.
3. Use the public Codespaces URL ending in `/mcp` and choose OAuth authentication. The server supports authorization code with PKCE and dynamic client registration.
4. Approve the requested accounting scopes in the browser consent screen. The authorization is bound to the organization selected in the LedgerMCP session.

For this workspace, the verified public endpoint shape is:

```
https://<codespace-name>-8000.<forwarding-domain>/mcp
```

Both `/mcp` and `/mcp/` are accepted. An unauthenticated MCP request returns `401` with a Bearer challenge pointing to RFC 9728 protected-resource metadata.
The tunnel URL changes when the Codespace is recreated. Recheck the `SITE_URL` and `MCP_RESOURCE_URI` environment if OAuth metadata points at an old URL.

### Endpoint
```
POST /mcp    (MCP Streamable HTTP)
```

### OAuth and Protected Resource Metadata
```
GET /.well-known/oauth-protected-resource
GET /.well-known/oauth-protected-resource/mcp
GET /.well-known/oauth-authorization-server
GET /.well-known/openid-configuration
POST /o/register/
```

OAuth supports authorization code and refresh-token grants, PKCE `S256`, dynamic client registration, and public clients. Access tokens are bound to one organization scope in the form `org:<organization-id>`; tool calls reject missing membership or resource-audience mismatches.

### MCP Tools

| Tool | Scope | Description |
|------|-------|-------------|
| `whoami` | `acct:read` | Authenticated user + organization context |
| `list_permissions` | `acct:read` | Effective permissions for current token |
| `get_trial_balance` | `acct:read` | Trial balance lines |
| `create_journal_draft` | `acct:draft` | Create a draft journal entry |
| `post_document` | `acct:post` | Post a journal (balance check enforced) |
| `list_pending_approvals` | `acct:read` + `approval.read` | List pending approval requests in the selected organization |
| `get_approval` | `acct:read` + `approval.read` | Read an approval proposal and its result |
| `approve_approval` | `acct:admin` + `approval.approve` | Atomically approve and execute a supported stored proposal |
| `reject_approval` | `acct:admin` + `approval.reject` | Reject a pending proposal |
| `cancel_approval` | `acct:admin` + `approval.reject` | Cancel a pending proposal |
| `search_accounts` | `acct:read` | Search accounts by name or code |
| `list_invoices` | `acct:read` | List organization sales invoices, optionally by status |
| `list_bills` | `acct:read` | List organization purchase bills, optionally by status |
| `list_journals` | `acct:read` | List organization journal entries |
| `list_inventory` | `acct:read` | List inventory products and recent stock moves |
| `get_profit_loss` | `acct:read` | Get P&L totals for a date range |
| `get_balance_sheet` | `acct:read` | Get balance sheet totals as of a date |
| `list_audit_logs` | `acct:read` | List recent organization audit records |

### Safety Controls (MCP)
- `post_document` validates organization ownership, journal balance, and period state, then creates a pending `ApprovalRequest`; it does not post immediately.
- Approval records retain the complete proposed payload, requesting user, MCP client, idempotency key, review actor/time, and execution result.
- Approval and execution occur in one database transaction; journal posting uses the shared posting service and period checks. Repeated idempotency keys are rejected as conflicts.
- Organization ID comes from the OAuth token, never from tool input. Approval reads and decisions also check organization membership and model permissions.
- The current approval executor supports journal posting proposals. The exposed mutation surface remains the tools listed above; the wider REST application domain is not yet fully represented as MCP tools.
- Agents cannot change passwords, MFA, roles, or transfer ownership through these MCP tools.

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
- Organization scope is numeric (`org:<id>`) and must match an existing membership
- Access tokens are accepted only for the configured MCP resource URI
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
| `CSRF_TRUSTED_ORIGINS` | Extra space-separated HTTPS/HTTP origins allowed to POST OAuth consent forms; for example `https://chatgpt.com http://localhost:8000` |

Django also derives trusted origins from `SITE_URL` plus `http://localhost:8000`, `http://127.0.0.1:8000`, and ChatGPT origins. Restart Uvicorn after changing public host or CSRF settings.

## Next Steps (Phase 6+)

- Postgres + Redis + Celery (currently sqlite3 for dev)
- Docker + docker-compose for production deployment
- Full OAuth client registration UI
- FBR production adapter (PRAL or licensed integrator)
- Recurring entries, cost centers, cash flow statement
- Multi-currency realized/unrealized gain/loss reporting
- Load testing (500 concurrent users) and security audit
