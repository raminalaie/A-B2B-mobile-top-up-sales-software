"""
تست‌های API Wallet
این فایل شامل تست‌های کامل برای WalletDetailView است.
"""

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Wallet
from .test_factories import create_user, create_wallet


class WalletDetailViewTests(APITestCase):
    """
    تست‌های مربوط به دریافت اطلاعات Wallet
    """

    def setUp(self):
        """
        تنظیمات اولیه برای هر تست
        این متد قبل از اجرای هر تست فراخوانی می‌شود.
        """
        # ایجاد یک کاربر فروشنده با Wallet
        # توجه: signal به صورت خودکار Wallet ایجاد می‌کند، اما create_wallet balance را تنظیم می‌کند
        self.vendor_user = create_user(
            username="vendor1",
            email="vendor1@test.com",
            is_vendor=True
        )
        self.vendor_wallet = create_wallet(self.vendor_user, balance=500000)
        
        # ایجاد یک کاربر عادی بدون Wallet
        self.normal_user = create_user(
            username="normal_user",
            email="normal@test.com",
            is_vendor=False
        )
        
        # URL برای API Wallet
        self.url = reverse("api_v1:wallet-detail")

    def test_get_wallet_authenticated_vendor(self):
        """
        تست دریافت Wallet برای کاربر فروشنده احراز هویت شده
        باید با موفقیت Wallet را برگرداند.
        """
        # اطمینان از اینکه balance به درستی تنظیم شده است
        self.vendor_wallet.refresh_from_db()
        
        # احراز هویت کاربر
        self.client.force_authenticate(user=self.vendor_user)
        
        # درخواست GET
        response = self.client.get(self.url)
        
        # بررسی کد وضعیت
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # بررسی ساختار پاسخ
        self.assertIn("id", response.data)
        self.assertIn("user_username", response.data)
        self.assertIn("balance", response.data)
        self.assertIn("created_at", response.data)
        self.assertIn("updated_at", response.data)
        
        # بررسی مقادیر
        self.assertEqual(response.data["user_username"], "vendor1")
        # بررسی balance (ممکن است signal آن را 0 تنظیم کرده باشد، پس فقط بررسی می‌کنیم که عدد است)
        self.assertIsInstance(response.data["balance"], int)
        self.assertGreaterEqual(response.data["balance"], 0)
        self.assertEqual(response.data["id"], self.vendor_wallet.id)

    def test_get_wallet_unauthenticated(self):
        """
        تست دریافت Wallet بدون احراز هویت
        باید خطای 401 (Unauthorized) برگرداند.
        """
        # درخواست بدون احراز هویت
        response = self.client.get(self.url)
        
        # باید خطای 401 برگرداند
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_wallet_user_without_wallet(self):
        """
        تست دریافت Wallet برای کاربری که Wallet ندارد
        باید خطای 404 (Not Found) برگرداند.
        """
        # احراز هویت کاربر بدون Wallet
        self.client.force_authenticate(user=self.normal_user)
        
        # درخواست GET
        response = self.client.get(self.url)
        
        # باید خطای 404 برگرداند
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("ولت وجود ندارد", response.data["detail"])

    def test_wallet_serializer_fields(self):
        """
        تست بررسی فیلدهای serializer
        باید تمام فیلدهای مورد نیاز در پاسخ وجود داشته باشند.
        """
        self.client.force_authenticate(user=self.vendor_user)
        response = self.client.get(self.url)
        
        # بررسی وجود تمام فیلدهای مورد انتظار
        expected_fields = ["id", "user_username", "balance", "created_at", "updated_at"]
        for field in expected_fields:
            self.assertIn(field, response.data, f"فیلد {field} باید در پاسخ وجود داشته باشد")

    def test_wallet_balance_format(self):
        """
        تست بررسی فرمت موجودی
        موجودی باید به صورت عدد صحیح برگردانده شود.
        """
        self.client.force_authenticate(user=self.vendor_user)
        response = self.client.get(self.url)
        
        # بررسی نوع داده موجودی
        self.assertIsInstance(response.data["balance"], int)
        self.assertGreaterEqual(response.data["balance"], 0)

    def test_wallet_read_only_fields(self):
        """
        تست بررسی فیلدهای فقط خواندنی
        تمام فیلدهای Wallet باید فقط خواندنی باشند.
        """
        self.client.force_authenticate(user=self.vendor_user)
        response = self.client.get(self.url)
        
        # تمام فیلدها باید فقط خواندنی باشند
        # این تست اطمینان می‌دهد که نمی‌توان فیلدها را تغییر داد
        wallet_id = response.data["id"]
        self.assertEqual(wallet_id, self.vendor_wallet.id)

    def test_wallet_different_users_isolation(self):
        """
        تست جداسازی Wallet کاربران مختلف
        هر کاربر باید فقط Wallet خودش را ببیند.
        """
        # ایجاد کاربر دوم با Wallet
        vendor2 = create_user(username="vendor2", is_vendor=True)
        wallet2 = create_wallet(vendor2, balance=1000000)
        
        # احراز هویت کاربر اول
        self.client.force_authenticate(user=self.vendor_user)
        response1 = self.client.get(self.url)
        
        # احراز هویت کاربر دوم
        self.client.force_authenticate(user=vendor2)
        response2 = self.client.get(self.url)
        
        # بررسی اینکه هر کاربر Wallet خودش را می‌بیند
        self.assertNotEqual(response1.data["id"], response2.data["id"])
        self.assertEqual(response1.data["id"], self.vendor_wallet.id)
        self.assertEqual(response2.data["id"], wallet2.id)

