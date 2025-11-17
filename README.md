# سیستم مدیریت کیف پول B2B برای فروش شارژ تلفن

## 📋 معرفی پروژه

این پروژه یک سیستم مدیریت کیف پول (Wallet) برای فروشندگان B2B است که امکان مدیریت موجودی، درخواست افزایش اعتبار، و شارژ شماره‌های تلفن را فراهم می‌کند. سیستم با استفاده از Django و Django REST Framework پیاده‌سازی شده و از معماری لایه‌ای (Layered Architecture) پیروی می‌کند.

## ✨ ویژگی‌های اصلی

### 🔐 احراز هویت و امنیت
- احراز هویت مبتنی بر JWT (JSON Web Token)
- پشتیبانی از دو نوع کاربر: عادی و فروشنده (Vendor)
- محافظت از API با استفاده از permissions

### 💰 مدیریت کیف پول
- سیستم کیف پول اختصاصی برای هر کاربر
- مدیریت موجودی با عملیات‌های thread-safe
- جلوگیری از race conditions با استفاده از database locking
- محاسبه و بررسی همخوانی حسابداری موجودی

### 📱 شارژ شماره تلفن
- شارژ شماره‌های تلفن با استفاده از موجودی کیف پول
- ثبت تمام تراکنش‌های شارژ
- لاگ‌گیری حرفه‌ای با فرمت JSON
- اعتبارسنجی شماره تلفن

### 💳 درخواست افزایش موجودی
- سیستم درخواست افزایش اعتبار برای فروشندگان
- مدیریت وضعیت درخواست‌ها (در انتظار، تأیید شده، رد شده)
- تأیید درخواست‌ها توسط ادمین

### 📊 مدیریت تراکنش‌ها
- ثبت کامل تمام تراکنش‌ها (افزایش اعتبار، شارژ تلفن، بازگشت وجه)
- ذخیره موجودی قبل و بعد از هر تراکنش
- ردیابی وضعیت تراکنش‌ها (موفق، ناموفق، در انتظار)
- تاریخچه کامل تراکنش‌ها

### 🎨 پنل مدیریت
- پنل مدیریت حرفه‌ای با استفاده از Django Jazzmin
- رابط کاربری فارسی و زیبا
- مدیریت کاربران، کیف پول‌ها، درخواست‌ها و تراکنش‌ها

### 📝 لاگ‌گیری
- سیستم لاگ‌گیری چندسطحی
- لاگ‌گیری اختصاصی برای فروش شارژ با فرمت JSON
- لاگ‌گیری خطاها در فایل جداگانه
- چرخش خودکار فایل‌های لاگ

## 🏗️ معماری سیستم

```
┌─────────────────────────────────────┐
│         API Layer (REST)            │
│  - Views (DRF)                      │
│  - Serializers                      │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Service Layer                  │
│  - WalletService                    │
│  - Business Logic                   │
│  - Transaction Management           │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Data Layer                     │
│  - Models (Django ORM)              │
│  - Database (PostgreSQL)            │
└─────────────────────────────────────┘
```

## 🛠️ تکنولوژی‌های استفاده شده

- **Backend Framework**: Django 5.2.8
- **API Framework**: Django REST Framework 3.15.2
- **Authentication**: JWT (djangorestframework-simplejwt)
- **Database**: PostgreSQL (با پشتیبانی از SQLite برای development)
- **Admin Panel**: Django Jazzmin
- **Debugging**: Django Debug Toolbar
- **Logging**: Python logging با فرمت‌های JSON و verbose

## 📦 ساختار پروژه

```
├── accounts/          # اپلیکیشن مدیریت کاربران و کیف پول
│   ├── models.py     # مدل‌های User و Wallet
│   └── signals.py    # سیگنال‌های Django
├── main/             # اپلیکیشن اصلی
│   ├── models.py     # مدل‌های CreditRequest, PhoneNumber, Transaction
│   ├── services.py   # سرویس‌های کسب و کار (WalletService)
│   ├── api/v1/       # API endpoints
│   │   ├── views/    # View classes
│   │   ├── serializers/  # Serializer classes
│   │   └── tests/    # تست‌های API
│   └── utils/        # ابزارهای کمکی (logging)
├── core/             # تنظیمات اصلی پروژه
│   ├── settings.py   # تنظیمات Django
│   └── urls.py       # URL routing
└── logs/             # فایل‌های لاگ
```

## 🔒 امنیت و قابلیت اطمینان

- استفاده از `select_for_update()` برای جلوگیری از race conditions
- عملیات‌های atomic با استفاده از `@transaction.atomic`
- بررسی موجودی قبل از انجام تراکنش
- ثبت کامل تمام تراکنش‌ها برای audit trail
- اعتبارسنجی ورودی‌ها در تمام سطوح

## 📈 تست‌ها

- تست‌های واحد برای API ها
- تست Serializers
- تست Services
- تست‌های یکپارچگی برای workflow کامل
- تست عملیات همزمان (concurrent operations)
- تست همخوانی حسابداری

## 🚀 نصب و راه‌اندازی

### پیش‌نیازها

- Python 3.8+
- PostgreSQL (یا SQLite برای development)
- pip

### مراحل نصب

1. **کلون کردن پروژه** (در صورت استفاده از Git):
```bash
git clone <repository-url>
cd test
```

2. **ایجاد محیط مجازی** (توصیه می‌شود):
```bash
python -m venv venv
source venv/bin/activate  # در Linux/Mac
# یا
venv\Scripts\activate  # در Windows
```

3. **نصب وابستگی‌ها**:
```bash
pip install -r requirements.txt
```

4. **تنظیم دیتابیس**:

برای PostgreSQL:
```bash
# تنظیم متغیرهای محیطی
export DB_NAME=test_db
export DB_USER=postgres
export DB_PASSWORD=postgres
export DB_HOST=localhost
export DB_PORT=5432
```

یا می‌توانید در فایل `core/settings.py` تنظیمات SQLite را فعال کنید (برای development).

5. **اجرای migrations**:
```bash
python manage.py migrate
```

6. **ایجاد superuser**:
```bash
python manage.py createsuperuser
```

7. **جمع‌آوری فایل‌های استاتیک** (اختیاری):
```bash
python manage.py collectstatic
```

8. **اجرای سرور**:
```bash
python manage.py runserver
```

سپس می‌توانید به آدرس‌های زیر دسترسی داشته باشید:
- API: `http://127.0.0.1:8000/api/v1/`
- Admin Panel: `http://127.0.0.1:8000/admin/`

## 📚 API Endpoints

### احراز هویت
برای استفاده از API، ابتدا باید token دریافت کنید:
```bash
POST /api/token/
POST /api/token/refresh/
```

### Wallet
- `GET /api/v1/wallet/` - دریافت اطلاعات کیف پول کاربر
- `GET /api/v1/wallet/integrity/` - بررسی همخوانی موجودی با تراکنش‌ها

### درخواست افزایش موجودی
- `POST /api/v1/credit-requests/` - ایجاد درخواست افزایش موجودی
- `GET /api/v1/credit-requests/list/` - لیست درخواست‌های کاربر

### شارژ تلفن
- `POST /api/v1/phone-charge/` - شارژ شماره تلفن

### تراکنش‌ها
- `GET /api/v1/transactions/` - لیست تراکنش‌های کاربر

## 📝 لاگ‌ها

سیستم لاگ‌گیری در پوشه `logs/` قرار دارد:

- `logs/django.log` - لاگ‌های عمومی Django
- `logs/phone_charges.log` - لاگ‌های فروش شارژ (فرمت JSON)
- `logs/errors.log` - لاگ‌های خطا

فایل‌های لاگ به صورت خودکار چرخش می‌کنند:
- `django.log` و `errors.log`: حداکثر 10 MB، 5 نسخه backup
- `phone_charges.log`: حداکثر 50 MB، 10 نسخه backup

## 👥 نقش‌ها و دسترسی‌ها

### کاربر عادی
- دسترسی به کیف پول و تراکنش‌های خود
- مشاهده موجودی

### فروشنده (Vendor)
- تمام دسترسی‌های کاربر عادی
- ایجاد درخواست افزایش موجودی
- شارژ شماره تلفن

### ادمین
- مدیریت کامل سیستم
- تأیید یا رد درخواست‌های افزایش موجودی
- مشاهده تمام کاربران، کیف پول‌ها و تراکنش‌ها
- دسترسی به پنل مدیریت

## 🔧 تنظیمات مهم

### متغیرهای محیطی

برای تنظیمات دیتابیس:
```bash
DB_NAME=test_db
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
```

### تنظیمات JWT

در فایل `core/settings.py`:
- `ACCESS_TOKEN_LIFETIME`: 5 روز
- `REFRESH_TOKEN_LIFETIME`: 30 روز

## 🧪 اجرای تست‌ها

```bash
# اجرای تمام تست‌ها
python manage.py test

# اجرای تست‌های یک اپلیکیشن خاص
python manage.py test main
python manage.py test accounts

# اجرای تست‌های یک فایل خاص
python manage.py test main.api.v1.tests.test_wallet
```

## 📖 مستندات بیشتر

برای اطلاعات بیشتر درباره معماری سیستم، فایل `ARCHITECTURE.md` را مطالعه کنید.

## 🤝 مشارکت

برای مشارکت در پروژه:
1. Fork کنید
2. یک branch جدید ایجاد کنید (`git checkout -b feature/AmazingFeature`)
3. تغییرات را commit کنید (`git commit -m 'Add some AmazingFeature'`)
4. Push کنید (`git push origin feature/AmazingFeature`)
5. یک Pull Request باز کنید

## 📄 مجوز

این پروژه برای استفاده داخلی توسعه یافته است.

## 👤 توسعه‌دهنده

برای اطلاعات بیشتر با تیم توسعه تماس بگیرید.

---

**آخرین بروزرسانی**: 2024

