# LedgerMCP Comprehensive Implementation Plan

## Goal
Deliver a multi-company, double-entry accounting web app (Django + Inertia/React) with a remote MCP server, per the SRS, in 8 phases.

## Context
- Empty repo; greenfield. SRS in attached file. Gap analysis at /artifacts/srs-gaps-report.md.
- Stack: Python 3.13, Django 5.2 LTS, inertia-django 2.x, React 19/TS/Inertia v3/Vite/Tailwind, Postgres, Celery+Redis, django-oauth-toolkit, mcp 2.4.x, S3.
- Verified: MCP spec 2026-07-28 real; SDK 2.4.x supports it; Inertia v3 supported by inertia-django 2.x.

## Key decisions
- Single service layer shared by web + MCP; permissions in service layer; org scoping + RLS.
- MCP stateless on /mcp, revision 2026-07-28.
- Money as Decimal/NUMERIC(19,4); DB-level balance check.
- Tokens: 15-min access, rotating refresh, hash storage; org ID from token never input.
- Risky actions → pending ApprovalRequest; agent cannot approve.

## Phases
1. Phase 0 Foundations (auth, orgs, RBAC, audit)
2. Phase 1 Core ledger (COA, journals, periods, reports)
3. Phase 2 Sales & purchases (AR/AP, tax)
4. Phase 3 Banking & inventory (recon, stock, multi-currency)
5. Phase 4 OAuth + MCP read/draft (CIMD, metadata, tools)
6. Phase 5 MCP actions + FBR adapter
7. Phase 6 Advanced (assets, payroll, budgets, portals)
8. Phase 7 Hardening & launch (security/load/a11y/backup)

## Risks
- DOT CIMD support version unverified → confirm early Phase 4; fallback custom OAuth.
- FBR rules change → isolated adapter; sandbox first.
- SDK/spec churn → pin mcp 2.4.x; abstract transport behind service layer.
- Django 6.2 LTS Apr 2027 → migration in Phase 7.

## Validation
- 100% posting/permission rules tested; 85% overall coverage.
- Acceptance criteria 1-10; NFR targets; OWASP ASVS L2; WCAG 2.2 AA.
- Load: 500 users, 500ms/5s. Backup drill <15min loss/<4h restore.

## Open questions
- Target markets beyond Pakistan? Payroll in v1? Risky actions without approval? FBR via PRAL or integrator?
- DOT CIMD version confirmation.
- Manufacturing scope (conflicts with inventory assembly).

## Out of scope (v1)
Native mobile, bank feeds, tax return filing, group consolidation, manufacturing (TBD).