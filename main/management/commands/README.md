## دستورات

### Case Test ساده

تست پایه با 2 فروشنده، 10 درخواست افزایش اعتبار، 1000 شارژ:

```bash
python manage.py test_database_lock --test=case
```

با پارامترهای سفارشی:

```bash
python manage.py test_database_lock --test=case \
    --vendors=2 \
    --credits=10 \
    --charges=1000 \
    --charge-amount=5000 \
    --credit-amount=100000
```

### تست موازی با Threading

```bash
python manage.py test_database_lock --test=thread
```

### تست موازی با Multiprocessing

```bash
python manage.py test_database_lock --test=process
```

### اجرای همه تست‌ها

```bash
python manage.py test_database_lock --test=all
```

## پارامترها

- `--test`: نوع تست (case, thread, process, all)
- `--vendors`: تعداد فروشنده‌ها (پیش‌فرض: 2)
- `--credits`: تعداد درخواست افزایش اعتبار (پیش‌فرض: 10)
- `--charges`: تعداد شارژ (پیش‌فرض: 1000)
- `--charge-amount`: مبلغ هر شارژ (پیش‌فرض: 5000)
- `--credit-amount`: مبلغ هر درخواست اعتبار (پیش‌فرض: 100000)

## خروجی

تست موجودی هر فروشنده را بررسی می‌کند و همخوانی حسابداری را نمایش می‌دهد:

- موجودی فعلی
- موجودی محاسبه شده از تراکنش‌ها
- موجودی مورد انتظار
- تعداد تراکنش‌های موفق و ناموفق

## تفاوت Threading و Multiprocessing

**Threading:**
- Memory مشترک
- GIL محدودیت دارد
- برای I/O-bound مناسب است

**Multiprocessing:**
- GIL محدودیت ندارد
- برای CPU-bound مناسب است
- Overhead بیشتر

