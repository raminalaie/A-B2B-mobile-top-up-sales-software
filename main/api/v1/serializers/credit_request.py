from rest_framework import serializers

from accounts.models import Wallet
from main.models import CreditRequest


class CreditRequestCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = CreditRequest
        fields = ("id", "amount", "status", "created_at", "description")
        read_only_fields = ("id", "status", "created_at")

    def validate_amount(self, value: int) -> int:
        if value <= 0:
            raise serializers.ValidationError("مبلغ باید بزرگ‌تر از صفر باشد.")
        return value

    def create(self, validated_data):
        request = self.context["request"]
        user = request.user

        if not getattr(user, "is_vendor", False):
            raise serializers.ValidationError(
                "فقط فروشنده‌ها می‌توانند درخواست افزایش موجودی ثبت کنند."
            )

        try:
            wallet = user.wallet
        except Wallet.DoesNotExist:
            raise serializers.ValidationError("برای این کاربر ولت تعریف نشده است.")

        return CreditRequest.objects.create(wallet=wallet, **validated_data)


class CreditRequestListSerializer(serializers.ModelSerializer):

    wallet_user = serializers.CharField(source="wallet.user.username", read_only=True)

    class Meta:
        model = CreditRequest
        fields = (
            "id",
            "wallet_user",
            "amount",
            "status",
            "created_at",
            "updated_at",
            "approved_at",
            "description",
        )
        read_only_fields = fields


