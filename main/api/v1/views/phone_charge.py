"""
View برای شارژ شماره تلفن
"""

from rest_framework import generics, permissions, status
from rest_framework.response import Response

from main.services import WalletService
from ..serializers import (
    PhoneChargeSerializer,
    PhoneChargeResponseSerializer,
    TransactionListSerializer,
)
from main.models import Transaction


class PhoneChargeView(generics.CreateAPIView):
    """
    API برای شارژ شماره تلفن توسط فروشنده
    
    این API از WalletService استفاده می‌کند که thread-safe است
    و از database transactions برای جلوگیری از race conditions استفاده می‌کند.
    """
    serializer_class = PhoneChargeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        """
        انجام عملیات شارژ
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # انجام شارژ (در serializer انجام می‌شود)
        result = serializer.save()
        
        # ساخت پاسخ
        response_serializer = PhoneChargeResponseSerializer(result)
        
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )


class TransactionListView(generics.ListAPIView):
    """
    نمایش لیست تراکنش‌های Wallet کاربر فعلی
    """
    serializer_class = TransactionListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        فقط تراکنش‌های مربوط به Wallet کاربر فعلی را برمی‌گرداند.
        """
        user = self.request.user
        try:
            wallet = user.wallet
            return Transaction.objects.filter(
                wallet=wallet
            ).select_related(
                "wallet",
                "wallet__user",
                "phone_number",
                "credit_request",
                "created_by"
            ).order_by("-created_at")
        except AttributeError:
            return Transaction.objects.none()


class WalletBalanceIntegrityView(generics.RetrieveAPIView):
    """
    بررسی همخوانی موجودی Wallet با تراکنش‌ها
    این API برای audit و بررسی صحت حسابداری استفاده می‌شود.
    """
    permission_classes = [permissions.IsAuthenticated]

    def retrieve(self, request, *args, **kwargs):
        """
        بررسی همخوانی موجودی
        """
        user = request.user
        try:
            wallet = user.wallet
        except AttributeError:
            return Response(
                {"error": "برای این کاربر ولت وجود ندارد."},
                status=status.HTTP_404_NOT_FOUND
            )

        # به‌روزرسانی wallet از دیتابیس
        wallet.refresh_from_db()

        # بررسی همخوانی
        is_consistent, current_balance, calculated_balance = (
            WalletService.verify_balance_integrity(wallet)
        )

        return Response({
            "is_consistent": is_consistent,
            "current_balance": current_balance,
            "calculated_balance": calculated_balance,
            "difference": current_balance - calculated_balance,
            "message": (
                "موجودی همخوانی دارد." if is_consistent
                else f"عدم همخوانی! تفاوت: {current_balance - calculated_balance:,} ریال"
            )
        })

