"""
تست‌های Integration (یکپارچه)
این فایل شامل تست‌های end-to-end برای سناریوهای کامل است.
"""

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Wallet
from main.models import CreditRequest
from .test_factories import create_user, create_wallet


class IntegrationTests(APITestCase):
    """
    تست‌های Integration برای سناریوهای کامل
    """

    def setUp(self):
        """
        تنظیمات اولیه برای هر تست
        """
        # ایجاد کاربر فروشنده
        self.vendor_user = create_user(
            username="vendor1",
            email="vendor1@test.com",
            password="testpass123",
            is_vendor=True
        )
        self.vendor_wallet = create_wallet(self.vendor_user, balance=1000000)

    def test_complete_workflow(self):
        """
        تست سناریوی کامل: لاگین -> دریافت Wallet -> ایجاد درخواست -> لیست درخواست‌ها
        این تست یک workflow کامل را شبیه‌سازی می‌کند.
        """
        # 1. لاگین
        login_url = reverse("token_obtain_pair")
        login_data = {
            "username": "vendor1",
            "password": "testpass123"
        }
        login_response = self.client.post(login_url, login_data, format="json")
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        access_token = login_response.data["access"]
        
        # استفاده از token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        
        # 2. دریافت اطلاعات Wallet
        wallet_url = reverse("api_v1:wallet-detail")
        wallet_response = self.client.get(wallet_url)
        self.assertEqual(wallet_response.status_code, status.HTTP_200_OK)
        self.assertEqual(wallet_response.data["balance"], 1000000)
        
        # 3. ایجاد درخواست افزایش موجودی
        credit_request_url = reverse("api_v1:credit-request-create")
        credit_request_data = {
            "amount": 500000,
            "description": "درخواست افزایش موجودی"
        }
        create_response = self.client.post(credit_request_url, credit_request_data, format="json")
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        credit_request_id = create_response.data["id"]
        
        # 4. دریافت لیست درخواست‌ها
        list_url = reverse("api_v1:credit-request-list")
        list_response = self.client.get(list_url)
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]["id"], credit_request_id)

    def test_multiple_credit_requests_workflow(self):
        """
        تست ایجاد چندین درخواست و بررسی لیست
        """
        # لاگین
        login_url = reverse("token_obtain_pair")
        login_response = self.client.post(
            login_url,
            {"username": "vendor1", "password": "testpass123"},
            format="json"
        )
        access_token = login_response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        
        # ایجاد چندین درخواست
        credit_request_url = reverse("api_v1:credit-request-create")
        amounts = [100000, 200000, 300000]
        
        for amount in amounts:
            response = self.client.post(
                credit_request_url,
                {"amount": amount, "description": f"درخواست {amount}"},
                format="json"
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        # بررسی لیست درخواست‌ها
        list_url = reverse("api_v1:credit-request-list")
        list_response = self.client.get(list_url)
        
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 3)
        
        # بررسی اینکه تمام درخواست‌ها در لیست هستند
        returned_amounts = [item["amount"] for item in list_response.data]
        for amount in amounts:
            self.assertIn(amount, returned_amounts)

    def test_user_isolation_workflow(self):
        """
        تست جداسازی داده‌های کاربران مختلف
        """
        # ایجاد کاربر دوم
        vendor2 = create_user(username="vendor2", password="testpass123", is_vendor=True)
        wallet2 = create_wallet(vendor2, balance=2000000)
        
        # لاگین کاربر اول
        login_url = reverse("token_obtain_pair")
        login_response1 = self.client.post(
            login_url,
            {"username": "vendor1", "password": "testpass123"},
            format="json"
        )
        access_token1 = login_response1.data["access"]
        
        # ایجاد درخواست برای کاربر اول
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token1}")
        credit_request_url = reverse("api_v1:credit-request-create")
        self.client.post(
            credit_request_url,
            {"amount": 100000, "description": "درخواست کاربر اول"},
            format="json"
        )
        
        # لاگین کاربر دوم
        login_response2 = self.client.post(
            login_url,
            {"username": "vendor2", "password": "testpass123"},
            format="json"
        )
        access_token2 = login_response2.data["access"]
        
        # ایجاد درخواست برای کاربر دوم
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token2}")
        self.client.post(
            credit_request_url,
            {"amount": 200000, "description": "درخواست کاربر دوم"},
            format="json"
        )
        
        # بررسی لیست درخواست‌های کاربر اول
        list_url = reverse("api_v1:credit-request-list")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token1}")
        list_response1 = self.client.get(list_url)
        
        # بررسی لیست درخواست‌های کاربر دوم
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token2}")
        list_response2 = self.client.get(list_url)
        
        # هر کاربر باید فقط درخواست‌های خودش را ببیند
        self.assertEqual(len(list_response1.data), 1)
        self.assertEqual(len(list_response2.data), 1)
        self.assertNotEqual(list_response1.data[0]["id"], list_response2.data[0]["id"])

    def test_error_handling_workflow(self):
        """
        تست مدیریت خطاها در workflow کامل
        """
        # لاگین
        login_url = reverse("token_obtain_pair")
        login_response = self.client.post(
            login_url,
            {"username": "vendor1", "password": "testpass123"},
            format="json"
        )
        access_token = login_response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        
        # تلاش برای ایجاد درخواست با مبلغ نامعتبر
        credit_request_url = reverse("api_v1:credit-request-create")
        invalid_response = self.client.post(
            credit_request_url,
            {"amount": -1000, "description": "مبلغ نامعتبر"},
            format="json"
        )
        
        # باید خطا برگرداند
        self.assertEqual(invalid_response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # بررسی اینکه درخواست ایجاد نشده است
        list_url = reverse("api_v1:credit-request-list")
        list_response = self.client.get(list_url)
        self.assertEqual(len(list_response.data), 0)

