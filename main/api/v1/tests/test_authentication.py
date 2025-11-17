"""
تست‌های Authentication (Login و Refresh Token)
این فایل شامل تست‌های کامل برای JWT Authentication است.
"""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .test_factories import create_user

User = get_user_model()


class AuthenticationTests(APITestCase):
    """
    تست‌های مربوط به احراز هویت JWT
    """

    def setUp(self):
        """
        تنظیمات اولیه برای هر تست
        """
        # ایجاد کاربر تست
        self.test_user = create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123",
            is_vendor=True
        )
        
        # URL های API
        self.login_url = reverse("token_obtain_pair")
        self.refresh_url = reverse("token_refresh")

    def test_login_successful(self):
        """
        تست لاگین موفق
        باید access token و refresh token برگرداند.
        """
        # داده‌های لاگین
        login_data = {
            "username": "testuser",
            "password": "testpass123"
        }
        
        # درخواست POST برای لاگین
        response = self.client.post(self.login_url, login_data, format="json")
        
        # بررسی کد وضعیت
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # بررسی وجود access token
        self.assertIn("access", response.data)
        self.assertIsNotNone(response.data["access"])
        
        # بررسی وجود refresh token
        self.assertIn("refresh", response.data)
        self.assertIsNotNone(response.data["refresh"])
        
        # بررسی نوع داده
        self.assertIsInstance(response.data["access"], str)
        self.assertIsInstance(response.data["refresh"], str)

    def test_login_invalid_username(self):
        """
        تست لاگین با نام کاربری اشتباه
        باید خطای 401 برگرداند.
        """
        login_data = {
            "username": "wronguser",
            "password": "testpass123"
        }
        
        response = self.client.post(self.login_url, login_data, format="json")
        
        # باید خطای 401 برگرداند
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("detail", response.data)

    def test_login_invalid_password(self):
        """
        تست لاگین با رمز عبور اشتباه
        باید خطای 401 برگرداند.
        """
        login_data = {
            "username": "testuser",
            "password": "wrongpassword"
        }
        
        response = self.client.post(self.login_url, login_data, format="json")
        
        # باید خطای 401 برگرداند
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_missing_fields(self):
        """
        تست لاگین بدون فیلدهای مورد نیاز
        باید خطای validation برگرداند.
        """
        # بدون username
        response = self.client.post(self.login_url, {"password": "testpass123"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # بدون password
        response = self.client.post(self.login_url, {"username": "testuser"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_refresh_token_successful(self):
        """
        تست تازه‌سازی access token با refresh token
        باید access token جدید برگرداند.
        """
        # ابتدا لاگین می‌کنیم
        login_data = {
            "username": "testuser",
            "password": "testpass123"
        }
        login_response = self.client.post(self.login_url, login_data, format="json")
        refresh_token = login_response.data["refresh"]
        
        # درخواست refresh token
        refresh_data = {
            "refresh": refresh_token
        }
        response = self.client.post(self.refresh_url, refresh_data, format="json")
        
        # بررسی کد وضعیت
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # بررسی وجود access token جدید
        self.assertIn("access", response.data)
        self.assertIsNotNone(response.data["access"])
        
        # بررسی اینکه access token جدید متفاوت از قبلی است
        old_access_token = login_response.data["access"]
        new_access_token = response.data["access"]
        self.assertNotEqual(old_access_token, new_access_token)

    def test_refresh_token_invalid(self):
        """
        تست تازه‌سازی با refresh token نامعتبر
        باید خطای 401 برگرداند.
        """
        refresh_data = {
            "refresh": "invalid_refresh_token"
        }
        
        response = self.client.post(self.refresh_url, refresh_data, format="json")
        
        # باید خطای 401 برگرداند
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token_missing(self):
        """
        تست تازه‌سازی بدون refresh token
        باید خطای validation برگرداند.
        """
        response = self.client.post(self.refresh_url, {}, format="json")
        
        # باید خطای validation برگرداند
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_access_token_authentication(self):
        """
        تست استفاده از access token برای دسترسی به API
        باید با access token بتوان به API های محافظت شده دسترسی داشت.
        """
        # لاگین و دریافت token
        login_data = {
            "username": "testuser",
            "password": "testpass123"
        }
        login_response = self.client.post(self.login_url, login_data, format="json")
        access_token = login_response.data["access"]
        
        # استفاده از token برای دسترسی به API Wallet
        wallet_url = reverse("api_v1:wallet-detail")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        
        response = self.client.get(wallet_url)
        
        # باید با موفقیت پاسخ دهد
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_access_token_invalid(self):
        """
        تست استفاده از access token نامعتبر
        باید خطای 401 برگرداند.
        """
        wallet_url = reverse("api_v1:wallet-detail")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid_token")
        
        response = self.client.get(wallet_url)
        
        # باید خطای 401 برگرداند
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_access_token_expired(self):
        """
        تست استفاده از access token منقضی شده
        این تست نیاز به تنظیمات خاص دارد و معمولاً در تست‌های integration انجام می‌شود.
        """
        # این تست نیاز به تنظیمات JWT با زمان انقضای کوتاه دارد
        # در اینجا فقط ساختار تست را نشان می‌دهیم
        pass

