from rest_framework import generics, permissions

from main.models import CreditRequest
from ..serializers import CreditRequestCreateSerializer, CreditRequestListSerializer


class CreditRequestCreateView(generics.CreateAPIView):
    """
    API برای ثبت درخواست افزایش موجودی توسط فروشنده.
    Generic View: CreateAPIView برای POST request.
    """

    queryset = CreditRequest.objects.all()
    serializer_class = CreditRequestCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        """
        در هنگام ایجاد، user را از request می‌گیریم
        و بررسی می‌کنیم که vendor باشد (در serializer انجام می‌شود).
        """
        serializer.save()


class CreditRequestListView(generics.ListAPIView):
    """
    نمایش لیست درخواست‌های افزایش موجودی کاربر فعلی (فروشنده).
    Generic View: ListAPIView برای GET request.
    """

    serializer_class = CreditRequestListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        فقط درخواست‌های مربوط به ولت کاربر فعلی را برمی‌گرداند.
        """
        user = self.request.user
        try:
            wallet = user.wallet
            return CreditRequest.objects.filter(wallet=wallet).select_related(
                "wallet", "wallet__user", "approved_by"
            )
        except AttributeError:
            return CreditRequest.objects.none()

