"""
Factory functions برای ایجاد داده‌های تست
این فایل شامل توابع کمکی برای ایجاد User، Wallet و CreditRequest در تست‌ها است.
"""

from accounts.models import User, Wallet
from main.models import CreditRequest


def create_user(username="testuser", email="test@example.com", password="testpass123", is_vendor=False, is_staff=False):
    """
    ایجاد یک کاربر تست
    
    Args:
        username: نام کاربری
        email: ایمیل
        password: رمز عبور
        is_vendor: آیا فروشنده است؟
        is_staff: آیا ادمین است؟
    
    Returns:
        User: کاربر ایجاد شده
    """
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        is_vendor=is_vendor,
        is_staff=is_staff,
    )
    return user


def create_wallet(user, balance=0):
    """
    ایجاد یک Wallet برای کاربر
    
    Args:
        user: کاربر مالک Wallet
        balance: موجودی اولیه
    
    Returns:
        Wallet: Wallet ایجاد شده
    """
    wallet, created = Wallet.objects.get_or_create(
        user=user,
        defaults={"balance": balance}
    )
    # اگر Wallet از قبل وجود داشت (مثلاً توسط signal ایجاد شده)، balance را به‌روزرسانی می‌کنیم
    if not created and wallet.balance != balance:
        wallet.balance = balance
        wallet.save(update_fields=["balance"])
    return wallet


def create_credit_request(wallet, amount=100000, status=CreditRequest.Status.PENDING, description="تست"):
    """
    ایجاد یک درخواست افزایش موجودی
    
    Args:
        wallet: Wallet مربوطه
        amount: مبلغ درخواستی
        status: وضعیت درخواست
        description: توضیحات
    
    Returns:
        CreditRequest: درخواست ایجاد شده
    """
    return CreditRequest.objects.create(
        wallet=wallet,
        amount=amount,
        status=status,
        description=description,
    )

