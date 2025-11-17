from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models, transaction
from django.db.models import F


class User(AbstractUser):
    is_vendor = models.BooleanField(
        default=False,
        verbose_name="فروشنده است؟",
        help_text="اگر فعال باشد، این کاربر نقش فروشنده B2B دارد.",
    )

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربرها"

    def __str__(self) -> str:
        return self.username


class Wallet(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallet",
        verbose_name="کاربر",
    )
    balance = models.PositiveIntegerField(
        default=0,
        verbose_name="موجودی",
        help_text="موجودی فعلی ولت (مثلاً به ریال)",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ بروزرسانی")

    class Meta:
        verbose_name = "ولت"
        verbose_name_plural = "ولت‌ها"

    def __str__(self) -> str:
        return f"ولت {self.user}"

    def increase_balance(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("مبلغ افزایش موجودی باید بزرگ‌تر از صفر باشد.")

        self.balance += amount
        self.save(update_fields=["balance", "updated_at"])

    def decrease_balance(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("مبلغ کاهش موجودی باید بزرگ‌تر از صفر باشد.")

        if self.balance < amount:
            raise ValueError("موجودی کافی نیست.")

        self.balance -= amount
        self.save(update_fields=["balance", "updated_at"])

    def get_balance(self):
        """
        دریافت موجودی فعلی Wallet
        """
        self.refresh_from_db()
        return self.balance


