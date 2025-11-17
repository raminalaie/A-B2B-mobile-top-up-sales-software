from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User, Wallet


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_wallet_for_vendor(sender, instance: User, created: bool, **kwargs):
    """
    بعد از ثبت‌نام کاربر، اگر فروشنده باشد و ولت نداشته باشد، ولت برای او ایجاد می‌شود.
    """
    if not created:
        return

    if getattr(instance, "is_vendor", False):
        Wallet.objects.get_or_create(user=instance)


