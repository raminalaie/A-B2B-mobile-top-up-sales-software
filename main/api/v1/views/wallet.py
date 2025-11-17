from rest_framework import generics, permissions
from rest_framework.exceptions import NotFound

from accounts.models import Wallet
from ..serializers import WalletSerializer


class WalletDetailView(generics.RetrieveAPIView):
    serializer_class = WalletSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        user = self.request.user
        try:
            return user.wallet
        except Wallet.DoesNotExist:
            raise NotFound("برای این کاربر ولت وجود ندارد.")

