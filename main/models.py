from django.conf import settings
from django.db import models
from django.db import transaction
from django.db.models import F, Q
from django.core.exceptions import ValidationError


class CreditRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأیید شده"
        REJECTED = "rejected", "رد شده"

    wallet = models.ForeignKey(
        "accounts.Wallet",
        on_delete=models.CASCADE,
        related_name="credit_requests",
        verbose_name="ولت",
    )
    amount = models.PositiveIntegerField(
        verbose_name="مبلغ درخواستی",
        help_text="مبلغ افزایش موجودی مورد درخواست فروشنده",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="وضعیت",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ بروزرسانی")

    approved_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="تاریخ تأیید",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="approved_credit_requests",
        verbose_name="تأییدکننده",
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name="توضیحات",
    )

    class Meta:
        verbose_name = "درخواست افزایش موجودی"
        verbose_name_plural = "درخواست‌های افزایش موجودی"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.wallet.user} - {self.amount} ({self.get_status_display()})"


class PhoneNumber(models.Model):
    """
    مدل شماره تلفن
    هر شماره تلفن می‌تواند توسط فروشنده‌های مختلف شارژ شود.
    """
    number = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="شماره تلفن",
        help_text="شماره تلفن به فرمت استاندارد (مثلاً 09123456789)",
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ بروزرسانی")

    class Meta:
        verbose_name = "شماره تلفن"
        verbose_name_plural = "شماره‌های تلفن"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return self.number

    def clean(self):
        """
        اعتبارسنجی شماره تلفن
        """
        # حذف فاصله‌ها و کاراکترهای اضافی
        self.number = "".join(filter(str.isdigit, self.number))
        
        if not self.number:
            raise ValidationError("شماره تلفن باید شامل حداقل یک رقم باشد.")
        
        if len(self.number) < 10 or len(self.number) > 15:
            raise ValidationError("شماره تلفن باید بین 10 تا 15 رقم باشد.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Transaction(models.Model):
    """
    مدل تراکنش برای ثبت تمام تغییرات موجودی Wallet
    """
    class TransactionType(models.TextChoices):
        CREDIT_INCREASE = "credit_increase", "افزایش اعتبار" 
        PHONE_CHARGE = "phone_charge", "شارژ شماره تلفن" 
        REFUND = "refund", "بازگشت وجه"  

    class Status(models.TextChoices):
        SUCCESS = "success", "موفق"
        FAILED = "failed", "ناموفق"
        PENDING = "pending", "در انتظار"

    wallet = models.ForeignKey(
        "accounts.Wallet",
        on_delete=models.PROTECT,
        related_name="transactions",
        verbose_name="ولت",
        db_index=True,
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TransactionType.choices,
        verbose_name="نوع تراکنش",
        db_index=True,
    )
    amount = models.PositiveIntegerField(
        verbose_name="مبلغ",
        help_text="مبلغ تراکنش (همیشه مثبت است، برای افزایش یا کاهش از transaction_type استفاده می‌شود)",
    )
    balance_before = models.PositiveIntegerField(
        verbose_name="موجودی قبل از تراکنش",
        help_text="موجودی Wallet قبل از انجام تراکنش",
    )
    balance_after = models.PositiveIntegerField(
        verbose_name="موجودی بعد از تراکنش",
        help_text="موجودی Wallet بعد از انجام تراکنش",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUCCESS,
        verbose_name="وضعیت",
        db_index=True,
    )
    
    # اطلاعات مربوط به شارژ شماره تلفن
    phone_number = models.ForeignKey(
        PhoneNumber,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
        verbose_name="شماره تلفن",
        help_text="شماره تلفنی که شارژ شده است (فقط برای تراکنش‌های شارژ)",
    )
    
    # اطلاعات مربوط به CreditRequest
    credit_request = models.ForeignKey(
        CreditRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
        verbose_name="درخواست افزایش موجودی",
        help_text="درخواست افزایش موجودی مرتبط (فقط برای تراکنش‌های افزایش اعتبار)",
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name="توضیحات",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_transactions",
        verbose_name="ایجادکننده",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")
    
    # فیلد برای ذخیره خطا در صورت ناموفق بودن تراکنش
    error_message = models.TextField(
        blank=True,
        null=True,
        verbose_name="پیام خطا",
    )

    class Meta:
        verbose_name = "تراکنش"
        verbose_name_plural = "تراکنش‌ها"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["wallet", "created_at"]),
            models.Index(fields=["transaction_type", "status"]),
            models.Index(fields=["phone_number", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.get_transaction_type_display()} - {self.amount} - {self.wallet.user}"

    def get_effective_amount(self) -> int:
        """
        محاسبه مبلغ مؤثر تراکنش
        برای افزایش اعتبار مثبت و برای شارژ منفی است.
        """
        if self.transaction_type == self.TransactionType.CREDIT_INCREASE:
            return self.amount
        elif self.transaction_type == self.TransactionType.PHONE_CHARGE:
            return -self.amount
        elif self.transaction_type == self.TransactionType.REFUND:
            return self.amount
        return 0

    @classmethod
    def calculate_wallet_balance(cls, wallet) -> int:
        """
        محاسبه موجودی Wallet بر اساس تراکنش‌ها
        این متد برای بررسی همخوانی حسابداری استفاده می‌شود.
        
        منطق محاسبه:
        1. موجودی اولیه = موجودی قبل از اولین تراکنش
        2. برای هر تراکنش، موجودی را به‌روزرسانی می‌کنیم
        3. موجودی نهایی = موجودی اولیه + مجموع تغییرات
        """
        transactions = cls.objects.filter(
            wallet=wallet,
            status=cls.Status.SUCCESS
        ).order_by("created_at")  # ترتیب زمانی مهم است
        
        # اگر تراکنشی وجود ندارد، موجودی فعلی را برمی‌گردانیم
        if not transactions.exists():
            return wallet.balance
        
        # موجودی اولیه = موجودی قبل از اولین تراکنش
        first_transaction = transactions.first()
        initial_balance = first_transaction.balance_before
        
        # محاسبه موجودی نهایی بر اساس تراکنش‌ها
        # موجودی نهایی = موجودی اولیه + مجموع تغییرات
        calculated_balance = initial_balance
        for transaction in transactions:
            calculated_balance += transaction.get_effective_amount()
        
        return max(0, calculated_balance)  # موجودی نمی‌تواند منفی باشد
