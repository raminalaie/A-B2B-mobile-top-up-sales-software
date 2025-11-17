"""
سرویس‌های کسب و کار برای عملیات پیچیده
این فایل شامل سرویس‌های thread-safe و transactional است.

⚠️ نکته مهم: تمام تغییرات موجودی Wallet باید از طریق این سرویس انجام شود
تا از race conditions و موجودی منفی جلوگیری شود.
"""

from decimal import Decimal
from typing import Optional, Tuple

from django.db import transaction
from django.db.models import F, Q
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import Wallet
from .models import PhoneNumber, Transaction
from .utils.logging import log_phone_charge


class WalletService:
    @staticmethod
    @transaction.atomic
    def charge_phone(
        wallet: Wallet,
        phone_number: str,
        amount: int,
        user,
        description: Optional[str] = None
    ) -> Tuple[Transaction, PhoneNumber]:

        if amount <= 0:
            raise ValidationError("مبلغ شارژ باید بزرگ‌تر از صفر باشد.")

        # پاکسازی شماره تلفن
        phone_number_clean = "".join(filter(str.isdigit, phone_number))

        locked_wallet = Wallet.objects.select_for_update(
            nowait=False,  # منتظر می‌ماند تا قفل آزاد شود
            skip_locked=False  # رکوردهای قفل شده را skip نمی‌کند
        ).get(pk=wallet.pk)
        
        # ذخیره موجودی قبل از تراکنش (برای ثبت تراکنش ناموفق در صورت نیاز)
        balance_before = locked_wallet.balance
        
        # دریافت یا ایجاد شماره تلفن (قبل از بررسی موجودی)
        phone_obj, created = PhoneNumber.objects.get_or_create(
            number=phone_number_clean
        )
        
        # بررسی موجودی کافی (با قفل)
        if locked_wallet.balance < amount:
            error_msg = f"موجودی کافی نیست. موجودی فعلی: {balance_before:,} ریال، مبلغ مورد نیاز: {amount:,} ریال"
            raise ValueError(error_msg)

        # ذخیره موجودی قبل از تراکنش
        balance_before = locked_wallet.balance

        rows_updated = Wallet.objects.filter(
            pk=locked_wallet.pk,
            balance__gte=amount  # فقط اگر موجودی کافی باشد
        ).update(
            balance=F("balance") - amount,
            updated_at=timezone.now()
        )
        
        # بررسی اینکه به‌روزرسانی انجام شده است
        if rows_updated == 0:
            raise ValueError(
                f"موجودی کافی نیست یا Wallet در حال استفاده است. "
                f"موجودی فعلی: {locked_wallet.balance:,} ریال، "
                f"مبلغ مورد نیاز: {amount:,} ریال"
            )

        # دریافت موجودی جدید
        locked_wallet.refresh_from_db()
        balance_after = locked_wallet.balance

        # ایجاد رکورد تراکنش
        transaction_obj = Transaction.objects.create(
            wallet=locked_wallet,
            transaction_type=Transaction.TransactionType.PHONE_CHARGE,
            amount=amount,
            balance_before=balance_before,
            balance_after=balance_after,
            status=Transaction.Status.SUCCESS,
            phone_number=phone_obj,
            description=description or f"شارژ شماره {phone_obj.number}",
            created_by=user,
        )

        # ثبت لاگ فروش شارژ موفق
        try:
            log_phone_charge(
                transaction_id=transaction_obj.id,
                user_id=user.id if user else None,
                username=user.username if user else 'Unknown',
                phone_number=phone_obj.number,
                amount=amount,
                balance_before=balance_before,
                balance_after=balance_after,
                status='success',
                description=description or f"شارژ شماره {phone_obj.number}",
            )
        except Exception as log_error:
            # اگر لاگ‌گیری خطا داد، نباید عملیات اصلی را مختل کند
            # فقط در console لاگ می‌کنیم
            import logging
            logging.getLogger('main.services').error(
                f"خطا در ثبت لاگ فروش شارژ: {str(log_error)}"
            )

        return transaction_obj, phone_obj

    @staticmethod
    @transaction.atomic
    def increase_balance(
        wallet: Wallet,
        amount: int,
        credit_request=None,
        user=None,
        description: Optional[str] = None
    ) -> Transaction:

        if amount <= 0:
            raise ValidationError("مبلغ باید بزرگ‌تر از صفر باشد.")


        locked_wallet = Wallet.objects.select_for_update(
            nowait=False,  # منتظر می‌ماند تا قفل آزاد شود
            skip_locked=False  # رکوردهای قفل شده را skip نمی‌کند
        ).get(pk=wallet.pk)
        balance_before = locked_wallet.balance

        # 🔒 افزایش موجودی به صورت atomic
        # استفاده از F() برای به‌روزرسانی atomic در دیتابیس
        # این کار در همان transaction و با همان قفل انجام می‌شود
        # بنابراین هیچ تراکنش همزمانی نمی‌تواند موجودی را تغییر دهد
        rows_updated = Wallet.objects.filter(
            pk=locked_wallet.pk
        ).update(
            balance=F("balance") + amount,
            updated_at=timezone.now()
        )
        
        # بررسی اینکه به‌روزرسانی انجام شده است
        if rows_updated == 0:
            raise ValueError("Wallet پیدا نشد یا در حال استفاده است.")

        locked_wallet.refresh_from_db()
        balance_after = locked_wallet.balance

        # ایجاد رکورد تراکنش
        transaction_obj = Transaction.objects.create(
            wallet=locked_wallet,
            transaction_type=Transaction.TransactionType.CREDIT_INCREASE,
            amount=amount,
            balance_before=balance_before,
            balance_after=balance_after,
            status=Transaction.Status.SUCCESS,
            credit_request=credit_request,
            description=description or "افزایش اعتبار",
            created_by=user,
        )

        return transaction_obj

    @staticmethod
    def verify_balance_integrity(wallet: Wallet) -> Tuple[bool, int, int]:

        # به‌روزرسانی wallet از دیتابیس
        wallet.refresh_from_db()
        current_balance = wallet.balance
        calculated_balance = Transaction.calculate_wallet_balance(wallet)
        
        is_consistent = current_balance == calculated_balance
        
        return is_consistent, current_balance, calculated_balance

    @staticmethod
    def get_wallet_balance_history(wallet: Wallet, limit: int = 100):
        return Transaction.objects.filter(
            wallet=wallet
        ).select_related(
            "phone_number",
            "credit_request",
            "created_by"
        ).order_by("-created_at")[:limit]
