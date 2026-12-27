from django.urls import path, include

urlpatterns = [
    # Ledger
    path('accounts/', include('ledger.urls_api')),
    path('journals/', include('ledger.urls_api_journals')),
    path('reports/', include('ledger.urls_api_reports')),
    # Trade
    path('parties/', include('trade.urls_api_parties')),
    path('invoices/', include('trade.urls_api_invoices')),
    path('bills/', include('trade.urls_api_bills')),
    path('payments/', include('trade.urls_api_payments')),
    path('tax-codes/', include('trade.urls_api_taxcodes')),
    # Banking
    path('bank-accounts/', include('banking.urls_api_bank')),
    path('statements/', include('banking.urls_api_statements')),
    path('cheques/', include('banking.urls_api_cheques')),
    # Inventory
    path('products/', include('inventory.urls_api_products')),
    path('warehouses/', include('inventory.urls_api_warehouses')),
    path('stock-moves/', include('inventory.urls_api_stock')),
    # Org
    path('org/', include('accounts.urls_api_org')),
    # FBR
    path('fbr/', include('fbr.urls')),
    # Payroll
    path('payroll/', include('payroll.urls')),
]