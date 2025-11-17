# Postman Collection

این پوشه شامل کلکشن کامل Postman برای تست API های پروژه است.

## فایل‌ها

### 1. API_Collection.json
کلکشن اصلی شامل تمام API های پروژه:
- **Authentication**: لاگین و تازه‌سازی توکن
- **Wallet**: مدیریت ولت
- **Credit Requests**: درخواست‌های افزایش موجودی

### 2. Environment.json
فایل Environment برای تنظیم متغیرهای محیطی:
- `base_url`: آدرس پایه سرور (پیش‌فرض: http://localhost:8000)
- `access_token`: توکن دسترسی (به صورت خودکار از لاگین پر می‌شود)
- `refresh_token`: توکن تازه‌سازی (به صورت خودکار از لاگین پر می‌شود)

## نحوه استفاده

### 1. Import کردن کلکشن
1. Postman را باز کنید
2. روی دکمه `Import` کلیک کنید
3. فایل `API_Collection.json` را انتخاب کنید
4. فایل `Environment.json` را نیز import کنید

### 2. تنظیم Environment
1. در Postman، Environment را روی `Local Development` تنظیم کنید
2. اگر سرور شما روی پورت دیگری اجرا می‌شود، `base_url` را تغییر دهید

### 3. استفاده از API ها

#### مرحله 1: لاگین
1. درخواست `Login - دریافت Access Token و Refresh Token` را اجرا کنید
2. `username` و `password` را وارد کنید
3. پس از موفقیت، توکن‌ها به صورت خودکار در Environment ذخیره می‌شوند

#### مرحله 2: استفاده از API های دیگر
- تمام API های دیگر به صورت خودکار از `access_token` استفاده می‌کنند
- اگر توکن منقضی شد، از `Refresh Token` استفاده کنید تا توکن جدید دریافت کنید

## API Endpoints

### Authentication
- `POST /api/auth/login/` - لاگین و دریافت توکن‌ها
- `POST /api/auth/refresh/` - تازه‌سازی Access Token

### Wallet
- `GET /api/v1/wallet/` - دریافت اطلاعات ولت

### Credit Requests
- `POST /api/v1/credit-requests/` - ثبت درخواست افزایش موجودی
- `GET /api/v1/credit-requests/list/` - لیست درخواست‌های افزایش موجودی

## نکات مهم

1. **احراز هویت**: تمام API های غیر از لاگین نیاز به Access Token دارند
2. **ذخیره خودکار توکن**: پس از لاگین موفق، توکن‌ها به صورت خودکار ذخیره می‌شوند
3. **تازه‌سازی توکن**: اگر Access Token منقضی شد، از endpoint Refresh Token استفاده کنید
4. **فروشنده بودن**: برای ثبت درخواست افزایش موجودی، کاربر باید `is_vendor=True` باشد

## مثال درخواست‌ها

### لاگین
```json
POST /api/auth/login/
{
    "username": "vendor1",
    "password": "password123"
}
```

### ثبت درخواست افزایش موجودی
```json
POST /api/v1/credit-requests/
Authorization: Bearer {access_token}
{
    "amount": 500000,
    "description": "درخواست افزایش موجودی برای خرید کالا"
}
```

