from decimal import Decimal

from .models import Account, JournalEntry, JournalLine, JournalStatus


def _posted_lines(org, from_date=None, to_date=None):
    qs = JournalLine.objects.filter(entry__organization=org, entry__status=JournalStatus.POSTED)
    if from_date:
        qs = qs.filter(entry__date__gte=from_date)
    if to_date:
        qs = qs.filter(entry__date__lte=to_date)
    return qs


def trial_balance(org, to_date=None):
    lines = _posted_lines(org, to_date=to_date)
    agg = {}
    for l in lines:
        a = l.account_id
        agg.setdefault(a, {"debit": Decimal("0"), "credit": Decimal("0")})
        agg[a]["debit"] += l.debit
        agg[a]["credit"] += l.credit
    result = []
    for acc in Account.objects.filter(organization=org, is_active=True):
        d = agg.get(acc.id, {"debit": Decimal("0"), "credit": Decimal("0")})
        net = d["debit"] - d["credit"]
        result.append({"account": acc, "debit": d["debit"], "credit": d["credit"], "balance": net})
    return result


def profit_and_loss(org, from_date, to_date):
    lines = _posted_lines(org, from_date=from_date, to_date=to_date)
    income = Decimal("0")
    expense = Decimal("0")
    for l in lines:
        if l.account.type == "income":
            income += (l.credit - l.debit)
        elif l.account.type == "expense":
            expense += (l.debit - l.credit)
    return {"income": income, "expense": expense, "net": income - expense}


def balance_sheet(org, to_date=None):
    tb = trial_balance(org, to_date=to_date)
    assets = liabilities = equity = Decimal("0")
    for r in tb:
        t = r["account"].type
        if t == "asset":
            assets += r["balance"]
        elif t == "liability":
            liabilities += -r["balance"]
        elif t == "equity":
            equity += -r["balance"]
    pl = profit_and_loss(org, None, to_date) if to_date else {"net": Decimal("0")}
    return {"assets": assets, "liabilities": liabilities, "equity": equity + pl["net"],
            "check": assets == liabilities + equity + pl["net"]}