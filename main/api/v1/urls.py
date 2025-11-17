from django.urls import path

from .views import (
    CreditRequestCreateView,
    CreditRequestListView,
    WalletDetailView,
    PhoneChargeView,
    TransactionListView,
    WalletBalanceIntegrityView,
)

app_name = "api_v1"

urlpatterns = [
    # Wallet
    path("wallet/", WalletDetailView.as_view(), name="wallet-detail"),
    path(
        "wallet/integrity/",
        WalletBalanceIntegrityView.as_view(),
        name="wallet-integrity",
    ),
    # Credit Requests
    path(
        "credit-requests/",
        CreditRequestCreateView.as_view(),
        name="credit-request-create",
    ),
    path(
        "credit-requests/list/",
        CreditRequestListView.as_view(),
        name="credit-request-list",
    ),
    # Phone Charge
    path(
        "phone-charge/",
        PhoneChargeView.as_view(),
        name="phone-charge",
    ),
    # Transactions
    path(
        "transactions/",
        TransactionListView.as_view(),
        name="transaction-list",
    ),
]

