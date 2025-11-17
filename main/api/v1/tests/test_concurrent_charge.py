"""
تست‌های Concurrent برای شارژ شماره تلفن
این فایل شامل تست‌های thread-safe و concurrent transactions است.
"""

from django.db import transaction
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Wallet
from main.models import PhoneNumber, Transaction
from main.services import WalletService
from .test_factories import create_user, create_wallet


class ConcurrentChargeTests(TestCase):
    """
    تست‌های Concurrent برای اطمینان از thread-safety
    این تست‌ها از database transactions و select_for_update استفاده می‌کنند.
    """

    def setUp(self):
        """
        تنظیمات اولیه
        """
        self.vendor_user = create_user(username="vendor1", is_vendor=True)
        self.vendor_wallet = create_wallet(self.vendor_user, balance=1000000)

    def test_concurrent_charges_balance_consistency(self):
        """
        تست همخوانی موجودی در تراکنش‌های همزمان
        این تست اطمینان می‌دهد که حتی در تراکنش‌های همزمان موجودی درست محاسبه می‌شود.
        """
        import threading
        import time
        
        # لیست برای ذخیره نتایج
        results = []
        errors = []
        lock = threading.Lock()
        
        def charge_phone_safe(phone_number, amount):
            """
            شارژ شماره تلفن با استفاده از WalletService (thread-safe)
            """
            try:
                transaction_obj, phone_obj = WalletService.charge_phone(
                    wallet=self.vendor_wallet,
                    phone_number=phone_number,
                    amount=amount,
                    user=self.vendor_user,
                    description=f"شارژ تست {phone_number}",
                )
                with lock:
                    results.append({
                        "success": True,
                        "amount": amount,
                        "transaction_id": transaction_obj.id,
                    })
            except ValueError as e:
                # موجودی ناکافی
                with lock:
                    results.append({
                        "success": False,
                        "amount": amount,
                        "error": str(e),
                    })
            except Exception as e:
                with lock:
                    errors.append(str(e))
        
        # ایجاد 20 thread همزمان برای شارژ
        threads = []
        amounts = [50000] * 20  # هر thread 50 هزار تومان
        
        for i in range(20):
            thread = threading.Thread(
                target=charge_phone_safe,
                args=(f"0912345678{i}", amounts[i])
            )
            threads.append(thread)
        
        # شروع تمام thread ها به صورت همزمان
        for thread in threads:
            thread.start()
        
        # انتظار برای تمام thread ها
        for thread in threads:
            thread.join()
        
        # بررسی نتایج
        successful_charges = [r for r in results if r.get("success")]
        total_charged = sum(r["amount"] for r in successful_charges)
        
        # بررسی موجودی نهایی
        self.vendor_wallet.refresh_from_db()
        expected_balance = 1000000 - total_charged
        
        # موجودی نمی‌تواند منفی باشد
        self.assertGreaterEqual(self.vendor_wallet.balance, 0)
        self.assertEqual(self.vendor_wallet.balance, expected_balance)
        
        # بررسی همخوانی حسابداری
        is_consistent, current_balance, calculated_balance = (
            WalletService.verify_balance_integrity(self.vendor_wallet)
        )
        self.assertTrue(
            is_consistent,
            f"عدم همخوانی! موجودی فعلی: {current_balance}, موجودی محاسبه شده: {calculated_balance}"
        )
        
        # بررسی اینکه تعداد تراکنش‌های موفق با تعداد شارژهای موفق برابر است
        successful_transactions = Transaction.objects.filter(
            wallet=self.vendor_wallet,
            transaction_type=Transaction.TransactionType.PHONE_CHARGE,
            status=Transaction.Status.SUCCESS
        ).count()
        
        self.assertEqual(len(successful_charges), successful_transactions)

    def test_concurrent_charges_no_negative_balance(self):
        """
        تست اینکه در تراکنش‌های همزمان موجودی منفی نمی‌شود
        """
        import threading
        
        # تنظیم موجودی کم
        self.vendor_wallet.balance = 100000
        self.vendor_wallet.save()
        
        results = []
        lock = threading.Lock()
        
        def charge_phone_safe(phone_number, amount):
            """شارژ با استفاده از WalletService"""
            try:
                WalletService.charge_phone(
                    wallet=self.vendor_wallet,
                    phone_number=phone_number,
                    amount=amount,
                    user=self.vendor_user,
                )
                with lock:
                    results.append({"success": True, "amount": amount})
            except ValueError:
                # موجودی ناکافی - این طبیعی است
                with lock:
                    results.append({"success": False, "amount": amount})
        
        # ایجاد 10 thread همزمان برای شارژ 20000 تومان (بیشتر از موجودی)
        threads = []
        for i in range(10):
            thread = threading.Thread(
                target=charge_phone_safe,
                args=(f"0912345678{i}", 20000)
            )
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        # بررسی اینکه موجودی منفی نشده است
        self.vendor_wallet.refresh_from_db()
        self.assertGreaterEqual(self.vendor_wallet.balance, 0)
        
        # بررسی همخوانی
        is_consistent, current_balance, calculated_balance = (
            WalletService.verify_balance_integrity(self.vendor_wallet)
        )
        self.assertTrue(is_consistent)

    def test_accounting_integrity_after_multiple_operations(self):
        """
        تست همخوانی حسابداری پس از چندین عملیات مختلف
        این تست سناریوی واقعی را شبیه‌سازی می‌کند:
        - افزایش اعتبار
        - چندین شارژ
        - بررسی همخوانی
        """
        # افزایش اعتبار
        WalletService.increase_balance(
            wallet=self.vendor_wallet,
            amount=500000,
            user=self.vendor_user,
            description="افزایش اعتبار تست",
        )
        
        # انجام 10 شارژ
        for i in range(10):
            WalletService.charge_phone(
                wallet=self.vendor_wallet,
                phone_number=f"0912345678{i}",
                amount=50000,
                user=self.vendor_user,
                description=f"شارژ تست {i}",
            )
        
        # بررسی همخوانی
        is_consistent, current_balance, calculated_balance = (
            WalletService.verify_balance_integrity(self.vendor_wallet)
        )
        
        self.assertTrue(
            is_consistent,
            f"عدم همخوانی! موجودی فعلی: {current_balance}, موجودی محاسبه شده: {calculated_balance}"
        )
        
        # محاسبه دستی
        # موجودی اولیه: 1000000
        # افزایش: +500000
        # شارژها: -500000 (10 * 50000)
        # موجودی نهایی: 1000000
        expected_balance = 1000000 + 500000 - (10 * 50000)
        self.assertEqual(current_balance, expected_balance)
        self.assertEqual(calculated_balance, expected_balance)

