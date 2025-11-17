from rest_framework import serializers

from accounts.models import Wallet


class WalletSerializer(serializers.ModelSerializer):
    """
    Serializer برای نمایش ولت کاربر فعلی (فروشنده).
    """

    user_username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Wallet
        fields = ("id", "user_username", "balance", "created_at", "updated_at")
        read_only_fields = fields

