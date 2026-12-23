# LedgerMCP — Complete Implementation Plan (covers SRS v1.0 fully)

## Goal
Deliver LedgerMCP per SRS v1.0: multi-company double-entry accounting web app (Django + Inertia/React) plus remote MCP server, across all M/S requirements, with full acceptance criteria.

## Context
- Greenfield repo (only plan file). SRS attached. Gap analysis: /artifacts/srs-gaps-report.md.
- Stack verified: Python 3.13, Django 5.2 LTS, inertia-django 2.x, React 19/TS/Inertia v3/Vite/Tailwind, Postgres, Celery+Redis, django-oauth-toolkit, mcp 2.4.x, S3.
- Branch: kilo/blissful-otter-agg (pushed).

## Architecture (ARC-1..5)
- Single service layer shared by web views and MCP tools.
- Permission check on every read/write in service layer.
- Every query scoped to one org; Postgres RLS as second guard.
- MCP stateless; no Inertia on MCP path.

## Phases

### Phase 0 — Foundations
- Auth: signup, email verify, login, logout, password reset, rate limit+lockout, MFA (TOTP+backup codes) for Owner/Admin. (AUTH-1..3)
- Orgs: create/switch, invite by email, settings (currency, fiscal year, TZ, tax numbers, logo, numbering). (ORG-1..2)
- RBAC: named permission codes, custom roles w/o escalation, ownership transfer/delete (Owner only), maker-checker above threshold, role change applies next request. (RBAC-1..5)
- Audit log append-only: user, org, action, before/after, time, IP, source, agent client. (COM-4)

### Phase 1 — Core ledger
- COA tree (asset/liability/equity/income/expense) with templates. (GL-1)
- Journals: draft/submitted/approved/posted/reversed; balance check; posted immutable; reversal corrections. (GL-2..4)
- Opening balances guided import. Recurring entries, cost centers, projects. (GL-5, GL-6)
- Lock periods; year-end close to retained earnings. (GL-7)
- Reports: TB, P&L, BS, cash flow (direct+indirect), GL, day book, party ledger, tax summary, AR/AP aging. (REP-1..2)
- Filters, comparison, drill-down, export PDF/XLSX/CSV. (REP-3)
- Dashboard (cash, AR, AP, income, expense). (REP-4)

### Phase 2 — Sales & purchases
- Customers, quotations, invoices, credit notes, receipts; partial payments, advances, allocation. (AR-1..2)
- PDF invoices, email send, recurring invoices, reminders, statements. (AR-3..4)
- Vendors, bills, debit notes, payments; PO match to receipts/bills; expense claims w/ attachments+approval; duplicate bill warn. (AP-1..4)
- Tax codes: rates, effective dates, inclusive/exclusive, withholding. (TAX-1)
- Sales/input tax reports. (TAX-2)

### Phase 3 — Banking, inventory, currency
- Cash/bank accounts, transfers, cheque register + printing. (BNK-1)
- Bank statement import CSV (OFX optional); reconciliation w/ suggested matches + saved report; auto-rules. (BNK-2..3)
- Inventory (S): products, units, warehouses, stock in/out/transfer/adjustment; weighted avg or FIFO (fixed after first entry); auto stock+COGS entries; low stock alerts; serial/batch, expiry, reorder. (INV-1..3)
- Multi-currency docs, stored rates, realized/unrealized gain-loss, period-end revaluation. (CUR-1)

### Phase 4 — Fixed assets, payroll, budgets (S/C)
- Asset register, SL/DB depreciation, disposal gain/loss. (FA-1)
- Payroll (C): employees, salary parts, deductions, pay runs, payslips, journal posting; editable tax slabs; Pakistan (FBR slabs, EOBI, SS, gratuity). (PAY-1)
- Budgets by account/period, actual-vs-budget report, revisions. (BUD-1)

### Phase 5 — FBR digital invoicing
- Separate adapter; sandbox first; queued submission, retry, dedup; failed items visible; store FBR invoice number + QR. (FBR-1..3)
- Registered businesses cannot tax-invoice until done.

### Phase 6 — OAuth + MCP read/draft
- DOT (verify CIMD version): auth code + PKCE S256, resource indicators (RFC 8707), CIMD (SSRF guards SEC-10), protected resource metadata (RFC 9728), AS metadata, `iss` (RFC 9207). (SEC-1..6)
- Tokens 15-min, rotating refresh, hash storage; never pass client token to external services. (SEC-6..7)
- Consent screen (client name/address, org, scopes, one org/grant); Connected agents page + revoke (instant). (SEC-8..9)
- Org kill switch (SAFE-9, S).
- MCP server /mcp Streamable HTTP 2026-07-28, stateless; Origin/version/header validation; tools/list filtered by token+role, fixed order, private cache; schemas + hints. (MCP-1..4)
- Effective permission = role ∩ scopes ∩ org agent policy; org ID from token; new grants read+draft; forbidden actions (AZ-1..4).
- Tools: Context, Lookup, Reports, Drafts, Banking (import/suggest/confirm). Resources: COA, tax codes, company profile. Prompts: month-end review, overdue follow-up, reconciliation help. (8.4)
- Safety: risky actions → ApprovalRequest w/ exact values, cancel on change; direct posting below threshold (S); idempotency keys; version checks; untrusted text; rate/page/daily limits; log all calls incl. refused. (SAFE-1..8)
- Errors as tool errors with codes. (8.6)

### Phase 7 — MCP actions + admin tools
- Actions: submit_for_approval, post_document, reverse_entry, void_document, send_invoice, close_period. (8.4)
- Admin: invite_user, change_user_role, update_settings. (8.4)
- Maker-checker above threshold (RBAC-4). Banking confirm_match needs post.

### Phase 8 — Common features & hardening
- Attachments (S3, signed links, size/type limits, virus scan), search (Postgres FTS), filters, pagination. (COM-1)
- CSV/XLSX import w/ preview+row errors; full data export. (COM-2)
- Email + in-app notifications w/ preferences. (COM-3)
- Security: password policy, 2FA methods, SSO (S), sessions, IP allowlist (S), web rate limiting+Captcha, CSP/HSTS, file scan, data residency (S), erasure process. (NFR-6)
- Testing: unit (posting/permission 100%), integration (RLS), E2E (Playwright), MCP contract, security (OWASP ASVS L2), load (500 users), a11y (axe). (NFR-9)
- Ops: backups/PITR drill, monitoring/alerts/SLOs, CI/CD, feature flags, migrations, zero-downtime deploy. (NFR-4,5,10)
- Accessibility WCAG 2.2 AA; responsive; keyboard-friendly; light/dark themes. (NFR-8, UI)

### Phase 9 — Launch
- Security pen test, load test, a11y audit, backup drill, docs/runbooks, onboarding import, launch checklist.

## Cross-cutting
- Search (Postgres FTS), notifications (SMTP+in-app), attachments (S3), templates (invoice/quote per org), webhooks (S), caching (Redis), real-time (WebSocket/SSE, S), i18n (English first, Urdu later).

## Data model
Identity: User, Organization, Membership, Role, Permission.
Ledger: Account, FiscalPeriod, JournalEntry, JournalLine.
Trade: Party, Product, Invoice, Bill, DocumentLine, Payment, Allocation, TaxCode.
Other: BankAccount, StatementLine, StockMove, Asset, Employee, PayRun, Budget, Attachment.
Agent: OAuthClient, AccessGrant, Token, AgentPolicy, ApprovalRequest, IdempotencyRecord.
Control: AuditLog, FbrSubmission.
All business records: organization_id, creator, timestamps, version.

## MCP extras (SRS 8.5/8.6)
- Resources subscriptions (S), sampling, elicitation, progress notifications, cancellation, pagination for large results, OAuth introspection/revocation, step-up auth, consent expiry, CIMD SSRF details, tool result size limits, MCP Apps (C), OpenTelemetry (C).

## Risks & mitigations
- DOT CIMD version → verify Phase 6; fallback custom OAuth.
- FBR rules change → isolated adapter; sandbox first; tax adviser review.
- Spec churn → pin mcp 2.4.x; abstract transport behind service layer.
- Django 6.2 LTS Apr 2027 → migration in Phase 9.
- Pakistan payroll complexity → editable slabs; phase as C/S.

## Validation / acceptance
- Acceptance criteria 1-10.
- NFR-1..10.
- 100% posting/permission rules; 85% coverage.
- OWASP ASVS L2; WCAG 2.2 AA.

## Gaps & security risks (addressed in plan)

### Gaps closed
- Cash flow statement (direct+indirect) in Phase 1.
- Pakistan payroll specifics (FBR slabs, EOBI, SS, gratuity) in Phase 4.
- Payment gateway + dunning + customer/vendor portals in Phase 2/3 (S).
- Auto-reconciliation rules engine in Phase 3.
- Document templates, full-text search, webhooks, bulk ops in cross-cutting/Phase 8.
- 2FA methods (TOTP+backup codes), password policy, session management in Phase 0/8.
- Backup/PITR drill, monitoring specifics, CI/CD in Phase 8/9.
- MCP subscriptions, sampling, elicitation, progress/cancellation, pagination, step-up auth, consent expiry in Phase 6 extras.

### Security risks & mitigations
- Token audience mix-up (RFC 9728/8707): validate `aud`; reject wrong-audience with 401.
- CIMD SSRF: block private IPs, size/time limits, no redirects to private (SEC-10).
- Confused deputy: org ID from token, never input; per-org grants.
- Privilege escalation: no one grants permissions they lack; custom roles capped by own perms.
- Token passthrough to FBR/email forbidden (SEC-7); separate service tokens.
- Idempotency keys on all writes (web + MCP) to prevent duplicates on retry.
- Optimistic locking via version number on edits (SAFE-5).
- Untrusted text in invoices/notes/attachments never changes permissions (SAFE-6).
- Rate/page/daily amount limits per user+client (SAFE-7).
- Append-only audit log; no edit/delete of posted entries; corrections via reversals.
- DB-level balance check + RLS as second guard.
- MFA required for Owner/Admin; login rate limits + lockout.
- Secrets/sensitive fields redacted in logs (SAFE-8).
- Org kill switch for all agent access (SAFE-9).
- Consent screen shows client name/address, org, scopes; one org per grant.
- Revocation immediate; role change applies next request.

## Open questions (SRS §14)
- Markets beyond Pakistan? Payroll in v1? Risky actions without approval? FBR via PRAL or integrator?
- Manufacturing scope (conflicts with inventory assembly).
- DOT CIMD version confirmation.

## Out of scope (v1)
Native mobile, direct bank feeds, country tax return filing, group consolidation, manufacturing (TBD).