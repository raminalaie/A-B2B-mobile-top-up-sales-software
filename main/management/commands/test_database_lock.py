"""
Management Command برای تست قفل دیتابیس و سیستم حسابداری

این command شامل:
1. Case Test ساده: 2 فروشنده، 10 افزایش اعتبار، 1000 شارژ
2. تست موازی با Threading
3. تست موازی با Multiprocessing

استفاده:
    python manage.py test_database_lock --test=case
    python manage.py test_database_lock --test=thread
    python manage.py test_database_lock --test=process
"""

import threading
import multiprocessing
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from django.core.management.base import BaseCommand
from django.db import transaction, connection
from django.utils import timezone

from accounts.models import User, Wallet
from main.models import PhoneNumber, Transaction
from main.services import WalletService


# تابع top-level برای multiprocessing (باید قابل pickle باشد)
def charge_process(process_id, wallet_id, user_id, charge_amount):
    """
    شارژ در process
    این تابع باید top-level باشد تا multiprocessing بتواند آن را pickle کند
    """
    # Import در process (برای multiprocessing)
    import django
    django.setup()
    from accounts.models import Wallet
    from main.services import WalletService
    from django.db import connection
    
    try:
        wallet = Wallet.objects.get(pk=wallet_id)
        user = wallet.user
        
        transaction_obj, phone_obj = WalletService.charge_phone(
            wallet=wallet,
            phone_number=f'0912345678{process_id % 100:02d}',
            amount=charge_amount,
            user=user,
            description=f'Process Test #{process_id}'
        )
        
        result = {
            'process_id': process_id,
            'success': True,
            'transaction_id': transaction_obj.id
        }
        
        # بستن connection بعد از استفاده
        connection.close()
        return result
    except ValueError:
        connection.close()
        return {
            'process_id': process_id,
            'success': False,
            'reason': 'موجودی ناکافی'
        }
    except Exception as e:
        try:
            connection.close()
        except:
            pass
        return {
            'process_id': process_id,
            'success': False,
            'error': str(e)
        }


class Command(BaseCommand):
    help = 'تست قفل دیتابیس و سیستم حسابداری'

    def add_arguments(self, parser):
        parser.add_argument(
            '--test',
            type=str,
            choices=['case', 'thread', 'process', 'all'],
            default='case',
            help='نوع تست (case: Case Test ساده, thread: تست موازی با threading, process: تست موازی با multiprocessing, all: همه)'
        )
        parser.add_argument(
            '--vendors',
            type=int,
            default=2,
            help='تعداد فروشنده‌ها (پیش‌فرض: 2)'
        )
        parser.add_argument(
            '--credits',
            type=int,
            default=10,
            help='تعداد افزایش اعتبار (پیش‌فرض: 10)'
        )
        parser.add_argument(
            '--charges',
            type=int,
            default=1000,
            help='تعداد شارژ (پیش‌فرض: 1000)'
        )
        parser.add_argument(
            '--charge-amount',
            type=int,
            default=5000,
            help='مبلغ هر شارژ (پیش‌فرض: 5000)'
        )
        parser.add_argument(
            '--credit-amount',
            type=int,
            default=100000,
            help='مبلغ هر افزایش اعتبار (پیش‌فرض: 100000)'
        )

    def handle(self, *args, **options):
        test_type = options['test']
        
        self.stdout.write('\n' + '='*80)
        self.stdout.write('تست قفل دیتابیس و سیستم حسابداری')
        self.stdout.write('='*80 + '\n')

        if test_type in ['case', 'all']:
            self.run_case_test(options)
        
        if test_type in ['thread', 'all']:
            self.run_thread_test(options)
        
        if test_type in ['process', 'all']:
            self.run_process_test(options)

    def run_case_test(self, options):
        """
        Case Test ساده:
        - حداقل 2 فروشنده
        - 10 درخواست افزایش اعتبار (CreditRequest) که توسط ادمین تأیید می‌شوند
        - 1000 شارژ (خرید)
        - در نهایت اعتبار فروشنده‌ها درست سنجی شود
        """
        from main.models import CreditRequest, Transaction, PhoneNumber
        from django.utils import timezone as tz
        from django.db import transaction as db_transaction
        
        self.stdout.write('\n' + '='*80)
        self.stdout.write('Case Test ساده')
        self.stdout.write('='*80 + '\n')

        num_vendors = options['vendors']
        num_credits = options['credits']
        num_charges = options['charges']
        charge_amount = options['charge_amount']
        credit_amount = options['credit_amount']

        self.stdout.write('پارامترهای تست:\n')
        self.stdout.write(f'  - تعداد فروشنده‌ها: {num_vendors}')
        self.stdout.write(f'  - تعداد درخواست افزایش اعتبار: {num_credits}')
        self.stdout.write(f'  - تعداد شارژ: {num_charges}')
        self.stdout.write(f'  - مبلغ هر شارژ: {charge_amount:,} ریال')
        self.stdout.write(f'  - مبلغ هر درخواست اعتبار: {credit_amount:,} ریال\n')

        # ایجاد ادمین برای تأیید درخواست‌ها
        admin_user, _ = User.objects.get_or_create(
            username='admin_test',
            defaults={
                'is_staff': True,
                'is_superuser': True,
                'is_vendor': False
            }
        )

        # ایجاد فروشنده‌ها
        vendors = []
        wallets = []
        initial_balances = []  # ذخیره موجودی اولیه
        
        # پاک کردن تراکنش‌ها و درخواست‌های قبلی (برای تست تمیز)
        for i in range(num_vendors):
            username = f'vendor_case_{i+1}'
            try:
                user = User.objects.get(username=username)
                if hasattr(user, 'wallet'):
                    # پاک کردن تراکنش‌ها و درخواست‌های قبلی
                    Transaction.objects.filter(wallet=user.wallet).delete()
                    CreditRequest.objects.filter(wallet=user.wallet).delete()
                    user.wallet.balance = 0
                    user.wallet.save()
            except User.DoesNotExist:
                pass
        
        for i in range(num_vendors):
            user, _ = User.objects.get_or_create(
                username=f'vendor_case_{i+1}',
                defaults={'is_vendor': True}
            )
            wallet, _ = Wallet.objects.get_or_create(
                user=user,
                defaults={'balance': 0}
            )
            wallet.balance = 0
            wallet.save()
            vendors.append(user)
            wallets.append(wallet)
            initial_balances.append(0)  # موجودی اولیه صفر است
            self.stdout.write(f'فروشنده {i+1} ایجاد شد: {user.username}')

        start_time = time.time()

        # مرحله 1: ایجاد درخواست‌های افزایش اعتبار
        self.stdout.write(f'\nمرحله 1: ایجاد {num_credits} درخواست افزایش اعتبار...\n')
        credit_requests = []
        for i in range(num_credits):
            vendor_idx = i % num_vendors
            wallet = wallets[vendor_idx]
            
            try:
                credit_request = CreditRequest.objects.create(
                    wallet=wallet,
                    amount=credit_amount,
                    status=CreditRequest.Status.PENDING,
                    description=f'درخواست افزایش اعتبار تست #{i+1}'
                )
                credit_requests.append(credit_request)
                if (i + 1) % 5 == 0:
                    self.stdout.write(f'  {i+1} درخواست ایجاد شد')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  خطا در ایجاد درخواست #{i+1}: {str(e)}'))

        # مرحله 2: تأیید درخواست‌ها توسط ادمین (افزایش موجودی)
        self.stdout.write(f'\nمرحله 2: تأیید {len(credit_requests)} درخواست توسط ادمین...\n')
        approved_requests = []
        credit_transactions = []
        now = tz.now()
        
        for i, credit_request in enumerate(credit_requests):
            try:
                # استفاده از WalletService برای افزایش موجودی (همان کاری که ادمین انجام می‌دهد)
                transaction_obj = WalletService.increase_balance(
                    wallet=credit_request.wallet,
                    amount=credit_request.amount,
                    credit_request=credit_request,
                    user=admin_user,
                    description=f'تأیید درخواست #{credit_request.id}'
                )
                
                # به‌روزرسانی وضعیت درخواست
                credit_request.status = CreditRequest.Status.APPROVED
                credit_request.approved_at = now
                credit_request.approved_by = admin_user
                credit_request.updated_at = now
                credit_request.save()
                
                approved_requests.append(credit_request)
                credit_transactions.append(transaction_obj)
                
                if (i + 1) % 5 == 0:
                    self.stdout.write(f'  {i+1} درخواست تأیید شد')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  خطا در تأیید درخواست #{credit_request.id}: {str(e)}'))

        # مرحله 3: انجام شارژها (خرید)
        self.stdout.write(f'\nمرحله 3: انجام {num_charges} شارژ (خرید)...\n')
        charge_transactions = []
        phone_counter = 0
        
        for i in range(num_charges):
            vendor_idx = i % num_vendors
            wallet = wallets[vendor_idx]
            phone_number = f'0912345678{phone_counter % 100:02d}'
            phone_counter += 1
            
            try:
                transaction_obj, phone_obj = WalletService.charge_phone(
                    wallet=wallet,
                    phone_number=phone_number,
                    amount=charge_amount,
                    user=vendors[vendor_idx],
                    description=f'شارژ (خرید) تست #{i+1}'
                )
                charge_transactions.append(transaction_obj)
                if (i + 1) % 100 == 0:
                    self.stdout.write(f'  {i+1} شارژ انجام شد ({len(charge_transactions)} موفق)')
            except ValueError as e:
                # موجودی ناکافی - ثبت تراکنش ناموفق
                error_msg = str(e)
                phone_number_clean = "".join(filter(str.isdigit, phone_number))
                
                # ثبت تراکنش ناموفق در transaction جداگانه
                try:
                    with db_transaction.atomic():
                        phone_obj, _ = PhoneNumber.objects.get_or_create(number=phone_number_clean)
                        wallet.refresh_from_db()  # به‌روزرسانی موجودی
                        
                        Transaction.objects.create(
                            wallet=wallet,
                            transaction_type=Transaction.TransactionType.PHONE_CHARGE,
                            amount=charge_amount,
                            balance_before=wallet.balance,
                            balance_after=wallet.balance,  # موجودی تغییر نکرده
                            status=Transaction.Status.FAILED,
                            phone_number=phone_obj,
                            description=f'شارژ (خرید) تست #{i+1} (ناموفق - موجودی ناکافی)',
                            created_by=vendors[vendor_idx],
                            error_message=error_msg
                        )
                except Exception as create_error:
                    # اگر ثبت تراکنش ناموفق هم خطا داد، فقط log می‌کنیم
                    pass
                
                if (i + 1) % 100 == 0:
                    self.stdout.write(f'  {i+1} شارژ انجام شد ({len(charge_transactions)} موفق، {i+1 - len(charge_transactions)} ناموفق)')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  خطا در شارژ #{i+1}: {str(e)}'))

        elapsed_time = time.time() - start_time

        # شمارش تراکنش‌های ناموفق
        failed_transactions = Transaction.objects.filter(
            wallet__in=wallets,
            transaction_type=Transaction.TransactionType.PHONE_CHARGE,
            status=Transaction.Status.FAILED
        )
        num_failed = failed_transactions.count()

        # بررسی نتایج
        self.stdout.write(f'\nنتایج:\n')
        self.stdout.write(f'زمان کل: {elapsed_time:.2f} ثانیه')
        self.stdout.write(f'درخواست‌های ایجاد شده: {len(credit_requests)}')
        self.stdout.write(f'درخواست‌های تأیید شده: {len(approved_requests)}')
        self.stdout.write(f'تراکنش‌های افزایش اعتبار: {len(credit_transactions)}')
        self.stdout.write(f'شارژهای موفق: {len(charge_transactions)}')
        self.stdout.write(f'شارژهای ناموفق: {num_failed} (تراکنش ثبت شده)')
        self.stdout.write(f'تلاش‌های ناموفق بدون ثبت: {num_charges - len(charge_transactions) - num_failed}')

        # بررسی موجودی هر فروشنده
        self.stdout.write(f'\nبررسی موجودی فروشنده‌ها:\n')
        all_consistent = True
        
        for i, wallet in enumerate(wallets):
            wallet.refresh_from_db()
            is_consistent, current_balance, calculated_balance = (
                WalletService.verify_balance_integrity(wallet)
            )
            
            # محاسبه دستی: موجودی اولیه + اعتبارهای تأیید شده - شارژها
            initial_balance = initial_balances[i]
            
            # مجموع اعتبارهای تأیید شده برای این Wallet
            total_credits = sum(
                cr.amount for cr in approved_requests 
                if cr.wallet == wallet
            )
            
            # مجموع شارژهای موفق برای این Wallet
            total_charges = sum(
                t.amount for t in charge_transactions 
                if t.wallet == wallet and t.transaction_type == Transaction.TransactionType.PHONE_CHARGE
            )
            
            # شمارش تراکنش‌های ناموفق برای این Wallet
            failed_charges_for_wallet = Transaction.objects.filter(
                wallet=wallet,
                transaction_type=Transaction.TransactionType.PHONE_CHARGE,
                status=Transaction.Status.FAILED
            ).count()
            
            expected_balance = initial_balance + total_credits - total_charges
            
            # نمایش جزئیات
            num_credits_for_wallet = len([cr for cr in approved_requests if cr.wallet == wallet])
            num_charges_for_wallet = len([t for t in charge_transactions if t.wallet == wallet])
            
            status_text = 'OK' if is_consistent and current_balance == expected_balance else 'FAIL'
            consistency_text = 'دارد' if is_consistent else 'ندارد'
            self.stdout.write(
                f'  [{status_text}] فروشنده {i+1} ({wallet.user.username}):\n'
                f'    - موجودی اولیه: {initial_balance:,} ریال\n'
                f'    - تعداد درخواست‌های تأیید شده: {num_credits_for_wallet}\n'
                f'    - مجموع اعتبارهای اضافه شده: {total_credits:,} ریال\n'
                f'    - تعداد شارژهای موفق: {num_charges_for_wallet}\n'
                f'    - تعداد شارژهای ناموفق (ثبت شده): {failed_charges_for_wallet}\n'
                f'    - مجموع شارژهای موفق: {total_charges:,} ریال\n'
                f'    - موجودی فعلی: {current_balance:,} ریال\n'
                f'    - موجودی محاسبه شده از تراکنش‌ها: {calculated_balance:,} ریال\n'
                f'    - موجودی مورد انتظار: {expected_balance:,} ریال\n'
                f'    - همخوانی: {consistency_text}\n'
            )
            
            if not is_consistent or current_balance != expected_balance:
                all_consistent = False

        if all_consistent:
            self.stdout.write(self.style.SUCCESS('\nهمه چیز درست است! موجودی همه فروشنده‌ها صحیح است.\n'))
        else:
            self.stdout.write(self.style.ERROR('\nمشکل! بعضی موجودی‌ها صحیح نیستند.\n'))

    def run_thread_test(self, options):
        """
        تست موازی با Threading
        """
        self.stdout.write('\n' + '='*80)
        self.stdout.write('تست موازی با Threading')
        self.stdout.write('='*80 + '\n')

        self.stdout.write('تفاوت Threading در Python:\n')
        self.stdout.write('  - Thread ها memory مشترک دارند\n')
        self.stdout.write('  - GIL (Global Interpreter Lock) محدودیت دارد\n')
        self.stdout.write('  - برای I/O-bound tasks مناسب است\n')
        self.stdout.write('  - برای CPU-bound tasks مناسب نیست\n\n')

        num_vendors = options['vendors']
        num_charges = options['charges']
        charge_amount = options['charge_amount']

        # ایجاد فروشنده‌ها
        vendors = []
        wallets = []
        # ایجاد ادمین برای افزایش اعتبار
        admin_user, _ = User.objects.get_or_create(
            username='admin_test',
            defaults={
                'is_staff': True,
                'is_superuser': True,
                'is_vendor': False
            }
        )
        
        for i in range(num_vendors):
            user, _ = User.objects.get_or_create(
                username=f'vendor_thread_{i+1}',
                defaults={'is_vendor': True}
            )
            wallet, _ = Wallet.objects.get_or_create(
                user=user,
                defaults={'balance': 0}
            )
            # پاک کردن تراکنش‌های قبلی (برای تست تمیز)
            from main.models import Transaction
            Transaction.objects.filter(wallet=wallet).delete()
            wallet.balance = 0
            wallet.save()
            
            # استفاده از WalletService برای افزایش موجودی (ثبت تراکنش)
            # موجودی اولیه: 500000 ریال
            WalletService.increase_balance(
                wallet=wallet,
                amount=500000,
                user=admin_user,
                description=f'موجودی اولیه برای تست Threading - فروشنده {i+1}'
            )
            vendors.append(user)
            wallets.append(wallet)

        results = []
        errors = []
        lock = threading.Lock()
        start_time = time.time()

        def charge_thread(thread_id, wallet, user):
            """شارژ در thread"""
            try:
                # بستن connection قبلی (برای threading)
                # این کار اطمینان می‌دهد که هر thread connection خودش را دارد
                connection.close()
                
                transaction_obj, phone_obj = WalletService.charge_phone(
                    wallet=wallet,
                    phone_number=f'0912345678{thread_id % 100:02d}',
                    amount=charge_amount,
                    user=user,
                    description=f'Thread Test #{thread_id}'
                )
                
                with lock:
                    results.append({
                        'thread_id': thread_id,
                        'success': True,
                        'wallet_id': wallet.id,
                        'transaction_id': transaction_obj.id
                    })
            except ValueError as e:
                with lock:
                    results.append({
                        'thread_id': thread_id,
                        'success': False,
                        'reason': 'موجودی ناکافی'
                    })
            except Exception as e:
                with lock:
                    errors.append(f'Thread {thread_id}: {str(e)}')
            finally:
                # بستن connection بعد از استفاده
                # این کار از تجمع connection ها جلوگیری می‌کند
                try:
                    connection.close()
                except:
                    pass

        # ایجاد و شروع thread ها
        # محدود کردن تعداد thread های همزمان برای جلوگیری از "too many connections"
        # استفاده از ThreadPoolExecutor برای مدیریت بهتر thread ها
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        threads = []
        max_workers = min(50, num_charges)  # حداکثر 50 thread همزمان
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for i in range(num_charges):
                vendor_idx = i % num_vendors
                future = executor.submit(
                    charge_thread,
                    i+1,
                    wallets[vendor_idx],
                    vendors[vendor_idx]
                )
                futures.append(future)
            
            # انتظار برای تمام thread ها
            for future in as_completed(futures):
                try:
                    future.result()  # برای گرفتن exception ها
                except Exception as e:
                    with lock:
                        errors.append(f'Thread error: {str(e)}')

        elapsed_time = time.time() - start_time

        # بررسی نتایج
        successful = [r for r in results if r.get('success')]
        failed = [r for r in results if not r.get('success')]

        self.stdout.write(f'\nنتایج Threading:\n')
        self.stdout.write(f'زمان کل: {elapsed_time:.2f} ثانیه')
        self.stdout.write(f'شارژهای موفق: {len(successful)}')
        self.stdout.write(f'شارژهای ناموفق: {len(failed)}')

        # بررسی موجودی
        self.stdout.write(f'\nبررسی موجودی:\n')
        all_consistent = True
        for i, wallet in enumerate(wallets):
            wallet.refresh_from_db()
            is_consistent, current_balance, calculated_balance = (
                WalletService.verify_balance_integrity(wallet)
            )
            
            status_text = 'OK' if is_consistent else 'FAIL'
            consistency_text = 'همخوانی دارد' if is_consistent else 'عدم همخوانی'
            self.stdout.write(
                f'  [{status_text}] فروشنده {i+1}: موجودی {current_balance:,} ریال ({consistency_text})\n'
            )
            
            if not is_consistent:
                all_consistent = False

        if all_consistent:
            self.stdout.write(self.style.SUCCESS('\nThreading: همه چیز درست است!\n'))
        else:
            self.stdout.write(self.style.ERROR('\nThreading: مشکل در همخوانی!\n'))

        if errors:
            self.stdout.write(self.style.WARNING(f'\nخطاها ({len(errors)}):\n'))
            for error in errors[:5]:
                self.stdout.write(f'  - {error}')
            if len(errors) > 5:
                self.stdout.write(f'  ... و {len(errors) - 5} خطای دیگر')

    def run_process_test(self, options):
        """
        تست موازی با Multiprocessing
        """
        self.stdout.write('\n' + '='*80)
        self.stdout.write('تست موازی با Multiprocessing')
        self.stdout.write('='*80 + '\n')

        self.stdout.write('تفاوت Multiprocessing در Python:\n')
        self.stdout.write('  - Process ها memory جداگانه دارند\n')
        self.stdout.write('  - GIL محدودیت ندارد\n')
        self.stdout.write('  - برای CPU-bound tasks مناسب است\n')
        self.stdout.write('  - برای I/O-bound tasks هم مناسب است\n')
        self.stdout.write('  - overhead بیشتر از threading دارد\n\n')

        num_vendors = options['vendors']
        num_charges = options['charges']
        charge_amount = options['charge_amount']

        # ایجاد فروشنده‌ها
        vendors = []
        wallets = []
        # ایجاد ادمین برای افزایش اعتبار
        admin_user, _ = User.objects.get_or_create(
            username='admin_test',
            defaults={
                'is_staff': True,
                'is_superuser': True,
                'is_vendor': False
            }
        )
        
        for i in range(num_vendors):
            user, _ = User.objects.get_or_create(
                username=f'vendor_process_{i+1}',
                defaults={'is_vendor': True}
            )
            wallet, _ = Wallet.objects.get_or_create(
                user=user,
                defaults={'balance': 0}
            )
            # پاک کردن تراکنش‌های قبلی (برای تست تمیز)
            from main.models import Transaction
            Transaction.objects.filter(wallet=wallet).delete()
            wallet.balance = 0
            wallet.save()
            
            # استفاده از WalletService برای افزایش موجودی (ثبت تراکنش)
            # موجودی اولیه: 500000 ریال
            WalletService.increase_balance(
                wallet=wallet,
                amount=500000,
                user=admin_user,
                description=f'موجودی اولیه برای تست Multiprocessing - فروشنده {i+1}'
            )
            vendors.append(user)
            wallets.append(wallet)

        # استفاده از Pool برای multiprocessing
        # تابع charge_process در سطح ماژول تعریف شده است (top-level)
        # محدود کردن تعداد process ها برای جلوگیری از مشکل connection
        start_time = time.time()
        
        # استفاده از max_workers کمتر برای جلوگیری از مشکل connection
        max_processes = min(10, num_charges)  # حداکثر 10 process همزمان
        
        with multiprocessing.Pool(processes=max_processes) as pool:
            tasks = []
            for i in range(num_charges):
                vendor_idx = i % num_vendors
                tasks.append((
                    i+1,
                    wallets[vendor_idx].id,
                    vendors[vendor_idx].id,
                    charge_amount
                ))
            
            results = pool.starmap(charge_process, tasks)

        elapsed_time = time.time() - start_time

        # بررسی نتایج
        successful = [r for r in results if r.get('success')]
        failed = [r for r in results if not r.get('success')]

        self.stdout.write(f'\nنتایج Multiprocessing:\n')
        self.stdout.write(f'زمان کل: {elapsed_time:.2f} ثانیه')
        self.stdout.write(f'شارژهای موفق: {len(successful)}')
        self.stdout.write(f'شارژهای ناموفق: {len(failed)}')

        # بررسی موجودی
        # بعد از multiprocessing، connection اصلی ممکن است قطع شده باشد
        # باید connection را دوباره باز کنیم
        from django.db import connections
        connections.close_all()  # بستن تمام connection های قدیمی
        
        self.stdout.write(f'\nبررسی موجودی:\n')
        all_consistent = True
        for i, wallet in enumerate(wallets):
            try:
                # refresh wallet از دیتابیس (connection جدید)
                wallet = Wallet.objects.get(pk=wallet.id)
                is_consistent, current_balance, calculated_balance = (
                    WalletService.verify_balance_integrity(wallet)
                )
                
                status_text = 'OK' if is_consistent else 'FAIL'
                consistency_text = 'همخوانی دارد' if is_consistent else 'عدم همخوانی'
                self.stdout.write(
                    f'  [{status_text}] فروشنده {i+1}: موجودی {current_balance:,} ریال ({consistency_text})\n'
                )
                
                if not is_consistent:
                    all_consistent = False
            except Exception as e:
                self.stdout.write(
                    f'  [FAIL] فروشنده {i+1}: خطا در بررسی موجودی: {str(e)}\n'
                )
                all_consistent = False

        if all_consistent:
            self.stdout.write(self.style.SUCCESS('\nMultiprocessing: همه چیز درست است!\n'))
        else:
            self.stdout.write(self.style.ERROR('\nMultiprocessing: مشکل در همخوانی!\n'))

        # مقایسه Threading vs Multiprocessing
        self.stdout.write('\nمقایسه Threading vs Multiprocessing:\n')
        self.stdout.write('  Threading:\n')
        self.stdout.write('    - Memory مشترک (سریع‌تر)\n')
        self.stdout.write('    - GIL محدودیت دارد\n')
        self.stdout.write('    - برای I/O-bound مناسب\n')
        self.stdout.write('  Multiprocessing:\n')
        self.stdout.write('    - GIL محدودیت ندارد\n')
        self.stdout.write('    - برای CPU-bound مناسب\n')
        self.stdout.write('    - Overhead بیشتر\n')
