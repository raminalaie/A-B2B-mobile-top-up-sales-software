"""
تست‌های API Credit Request
این فایل شامل تست‌های کامل برای CreditRequestCreateView و CreditRequestListView است.
"""

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Wallet
from main.models import CreditRequest
from .test_factories import create_user, create_wallet, create_credit_request


class CreditRequestCreateViewTests(APITestCase):
    """
    تست‌های مربوط به ایجاد درخواست افزایش موجودی
    """

    def setUp(self):
        """
        تنظیمات اولیه برای هر تست
        """
        # ایجاد کاربر فروشنده با Wallet
        self.vendor_user = create_user(
            username="vendor1",
            email="vendor1@test.com",
            is_vendor=True
        )
        self.vendor_wallet = create_wallet(self.vendor_user, balance=500000)
        
        # ایجاد کاربر عادی (غیر فروشنده)
        self.normal_user = create_user(
            username="normal_user",
            email="normal@test.com",
            is_vendor=False
        )
        create_wallet(self.normal_user)
        
        # URL برای API ایجاد درخواست
        self.url = reverse("api_v1:credit-request-create")
        
        # داده‌های معتبر برای ایجاد درخواست
        self.valid_data = {
            "amount": 200000,
            "description": "درخواست افزایش موجودی برای خرید کالا"
        }

    def test_create_credit_request_authenticated_vendor(self):
        """
        تست ایجاد درخواست توسط فروشنده احراز هویت شده
        باید با موفقیت درخواست ایجاد شود.
        """
        # احراز هویت کاربر فروشنده
        self.client.force_authenticate(user=self.vendor_user)
        
        # شمارش درخواست‌ها قبل از ایجاد
        initial_count = CreditRequest.objects.count()
        
        # درخواست POST
        response = self.client.post(self.url, self.valid_data, format="json")
        
        # بررسی کد وضعیت
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        # بررسی افزایش تعداد درخواست‌ها
        self.assertEqual(CreditRequest.objects.count(), initial_count + 1)
        
        # بررسی ساختار پاسخ
        self.assertIn("id", response.data)
        self.assertIn("amount", response.data)
        self.assertIn("status", response.data)
        self.assertIn("created_at", response.data)
        
        # بررسی مقادیر
        self.assertEqual(response.data["amount"], 200000)
        self.assertEqual(response.data["status"], CreditRequest.Status.PENDING)
        self.assertEqual(response.data["description"], "درخواست افزایش موجودی برای خرید کالا")
        
        # بررسی اینکه درخواست در دیتابیس ایجاد شده است
        credit_request = CreditRequest.objects.get(id=response.data["id"])
        self.assertEqual(credit_request.wallet, self.vendor_wallet)
        self.assertEqual(credit_request.amount, 200000)

    def test_create_credit_request_unauthenticated(self):
        """
        تست ایجاد درخواست بدون احراز هویت
        باید خطای 401 (Unauthorized) برگرداند.
        """
        # درخواست بدون احراز هویت
        response = self.client.post(self.url, self.valid_data, format="json")
        
        # باید خطای 401 برگرداند
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_credit_request_non_vendor(self):
        """
        تست ایجاد درخواست توسط کاربر غیر فروشنده
        باید خطای validation برگرداند.
        """
        # احراز هویت کاربر عادی
        self.client.force_authenticate(user=self.normal_user)
        
        # درخواست POST
        response = self.client.post(self.url, self.valid_data, format="json")
        
        # باید خطای validation برگرداند
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # بررسی پیام خطا (ممکن است در لیست ErrorDetail باشد)
        error_message = str(response.data)
        self.assertTrue(
            "فقط فروشنده" in error_message or "فروشنده" in error_message,
            f"پیام خطا باید شامل 'فروشنده' باشد. پیام: {error_message}"
        )

    def test_create_credit_request_invalid_amount_zero(self):
        """
        تست ایجاد درخواست با مبلغ صفر
        باید خطای validation برگرداند.
        """
        self.client.force_authenticate(user=self.vendor_user)
        
        invalid_data = {
            "amount": 0,
            "description": "تست"
        }
        
        response = self.client.post(self.url, invalid_data, format="json")
        
        # باید خطای validation برگرداند
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # بررسی پیام خطا
        error_message = str(response.data)
        self.assertTrue(
            "باید بزرگ" in error_message or "بزرگ‌تر" in error_message,
            f"پیام خطا باید شامل 'باید بزرگ‌تر' باشد. پیام: {error_message}"
        )

    def test_create_credit_request_invalid_amount_negative(self):
        """
        تست ایجاد درخواست با مبلغ منفی
        باید خطای validation برگرداند.
        """
        self.client.force_authenticate(user=self.vendor_user)
        
        invalid_data = {
            "amount": -1000,
            "description": "تست"
        }
        
        response = self.client.post(self.url, invalid_data, format="json")
        
        # باید خطای validation برگرداند
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_credit_request_without_description(self):
        """
        تست ایجاد درخواست بدون توضیحات
        باید با موفقیت ایجاد شود (description اختیاری است).
        """
        self.client.force_authenticate(user=self.vendor_user)
        
        data_without_description = {
            "amount": 300000
        }
        
        response = self.client.post(self.url, data_without_description, format="json")
        
        # باید با موفقیت ایجاد شود
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data.get("description"))

    def test_create_credit_request_user_without_wallet(self):
        """
        تست ایجاد درخواست توسط کاربری که Wallet ندارد
        توجه: signal برای vendor به صورت خودکار Wallet ایجاد می‌کند
        پس این تست را برای کاربر non-vendor انجام می‌دهیم که Wallet ندارد
        """
        # ایجاد کاربر non-vendor بدون Wallet (signal برای non-vendor Wallet ایجاد نمی‌کند)
        user_without_wallet = create_user(username="no_wallet", is_vendor=False)
        # حذف Wallet در صورت وجود (برای اطمینان)
        Wallet.objects.filter(user=user_without_wallet).delete()
        
        self.client.force_authenticate(user=user_without_wallet)
        
        response = self.client.post(self.url, self.valid_data, format="json")
        
        # باید خطای validation برگرداند (یا خطای non-vendor یا خطای بدون wallet)
        # چون کاربر non-vendor است، باید خطای "فقط فروشنده‌ها" را بگیرد
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_credit_request_read_only_fields(self):
        """
        تست بررسی فیلدهای فقط خواندنی
        فیلدهای id، status و created_at باید به صورت خودکار تنظیم شوند.
        """
        self.client.force_authenticate(user=self.vendor_user)
        
        response = self.client.post(self.url, self.valid_data, format="json")
        
        # بررسی اینکه فیلدهای readonly به درستی تنظیم شده‌اند
        self.assertIsNotNone(response.data["id"])
        self.assertEqual(response.data["status"], CreditRequest.Status.PENDING)
        self.assertIsNotNone(response.data["created_at"])


class CreditRequestListViewTests(APITestCase):
    """
    تست‌های مربوط به لیست درخواست‌های افزایش موجودی
    """

    def setUp(self):
        """
        تنظیمات اولیه برای هر تست
        """
        # ایجاد کاربر فروشنده با Wallet
        self.vendor_user = create_user(
            username="vendor1",
            email="vendor1@test.com",
            is_vendor=True
        )
        self.vendor_wallet = create_wallet(self.vendor_user, balance=500000)
        
        # ایجاد کاربر فروشنده دوم
        self.vendor2_user = create_user(
            username="vendor2",
            email="vendor2@test.com",
            is_vendor=True
        )
        self.vendor2_wallet = create_wallet(self.vendor2_user, balance=1000000)
        
        # ایجاد چند درخواست برای vendor1
        self.credit_request1 = create_credit_request(
            self.vendor_wallet,
            amount=100000,
            status=CreditRequest.Status.PENDING,
            description="درخواست اول"
        )
        self.credit_request2 = create_credit_request(
            self.vendor_wallet,
            amount=200000,
            status=CreditRequest.Status.APPROVED,
            description="درخواست دوم"
        )
        self.credit_request3 = create_credit_request(
            self.vendor_wallet,
            amount=300000,
            status=CreditRequest.Status.REJECTED,
            description="درخواست سوم"
        )
        
        # ایجاد درخواست برای vendor2 (نباید در لیست vendor1 نمایش داده شود)
        self.credit_request_other = create_credit_request(
            self.vendor2_wallet,
            amount=500000,
            status=CreditRequest.Status.PENDING,
            description="درخواست کاربر دیگر"
        )
        
        # URL برای API لیست درخواست‌ها
        self.url = reverse("api_v1:credit-request-list")

    def test_list_credit_requests_authenticated_vendor(self):
        """
        تست دریافت لیست درخواست‌ها برای فروشنده احراز هویت شده
        باید فقط درخواست‌های مربوط به Wallet کاربر را برگرداند.
        """
        # احراز هویت کاربر فروشنده
        self.client.force_authenticate(user=self.vendor_user)
        
        # درخواست GET
        response = self.client.get(self.url)
        
        # بررسی کد وضعیت
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # بررسی اینکه پاسخ یک لیست است
        self.assertIsInstance(response.data, list)
        
        # بررسی تعداد درخواست‌ها (باید 3 تا باشد)
        self.assertEqual(len(response.data), 3)
        
        # بررسی اینکه فقط درخواست‌های vendor1 برگردانده شده‌اند
        returned_ids = [item["id"] for item in response.data]
        self.assertIn(self.credit_request1.id, returned_ids)
        self.assertIn(self.credit_request2.id, returned_ids)
        self.assertIn(self.credit_request3.id, returned_ids)
        self.assertNotIn(self.credit_request_other.id, returned_ids)

    def test_list_credit_requests_unauthenticated(self):
        """
        تست دریافت لیست درخواست‌ها بدون احراز هویت
        باید خطای 401 (Unauthorized) برگرداند.
        """
        # درخواست بدون احراز هویت
        response = self.client.get(self.url)
        
        # باید خطای 401 برگرداند
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_credit_requests_empty_list(self):
        """
        تست دریافت لیست درخواست‌ها برای کاربری که درخواستی ندارد
        باید لیست خالی برگرداند.
        """
        # ایجاد کاربر جدید بدون درخواست
        new_vendor = create_user(username="new_vendor", is_vendor=True)
        create_wallet(new_vendor)
        
        self.client.force_authenticate(user=new_vendor)
        
        response = self.client.get(self.url)
        
        # باید لیست خالی برگرداند
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)
        self.assertIsInstance(response.data, list)

    def test_list_credit_requests_serializer_fields(self):
        """
        تست بررسی فیلدهای serializer در لیست
        باید تمام فیلدهای مورد نیاز در هر آیتم وجود داشته باشند.
        """
        self.client.force_authenticate(user=self.vendor_user)
        response = self.client.get(self.url)
        
        # بررسی فیلدهای هر آیتم
        expected_fields = [
            "id",
            "wallet_user",
            "amount",
            "status",
            "created_at",
            "updated_at",
            "approved_at",
            "description",
        ]
        
        if response.data:
            for field in expected_fields:
                self.assertIn(field, response.data[0], f"فیلد {field} باید در پاسخ وجود داشته باشد")

    def test_list_credit_requests_user_isolation(self):
        """
        تست جداسازی درخواست‌های کاربران مختلف
        هر کاربر باید فقط درخواست‌های خودش را ببیند.
        """
        # دریافت لیست vendor1
        self.client.force_authenticate(user=self.vendor_user)
        response1 = self.client.get(self.url)
        ids1 = [item["id"] for item in response1.data]
        
        # دریافت لیست vendor2
        self.client.force_authenticate(user=self.vendor2_user)
        response2 = self.client.get(self.url)
        ids2 = [item["id"] for item in response2.data]
        
        # بررسی اینکه لیست‌ها متفاوت هستند
        self.assertNotEqual(ids1, ids2)
        self.assertIn(self.credit_request_other.id, ids2)
        self.assertNotIn(self.credit_request_other.id, ids1)

    def test_list_credit_requests_ordering(self):
        """
        تست مرتب‌سازی درخواست‌ها
        درخواست‌ها باید بر اساس created_at به صورت نزولی مرتب شوند (جدیدترین اول).
        """
        self.client.force_authenticate(user=self.vendor_user)
        response = self.client.get(self.url)
        
        # بررسی مرتب‌سازی (باید نزولی باشد - جدیدترین اول)
        if len(response.data) > 1:
            for i in range(len(response.data) - 1):
                current_created = response.data[i]["created_at"]
                next_created = response.data[i + 1]["created_at"]
                # باید جدیدترین اول باشد
                self.assertGreaterEqual(current_created, next_created)

    def test_list_credit_requests_user_without_wallet(self):
        """
        تست دریافت لیست برای کاربری که Wallet ندارد
        باید لیست خالی برگرداند.
        """
        # ایجاد کاربر بدون Wallet
        user_without_wallet = create_user(username="no_wallet", is_vendor=True)
        
        self.client.force_authenticate(user=user_without_wallet)
        response = self.client.get(self.url)
        
        # باید لیست خالی برگرداند
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

