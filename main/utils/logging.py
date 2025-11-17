"""
سیستم لاگ‌گیری حرفه‌ای برای فروش شارژ
"""

import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from django.utils import timezone


class JSONFormatter(logging.Formatter):
    """
    Formatter برای تبدیل لاگ‌ها به فرمت JSON
    این فرمت برای parsing و analysis بهتر است
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """
        تبدیل LogRecord به JSON string
        """
        log_data = {
            'timestamp': timezone.now().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        
        # اضافه کردن extra fields اگر وجود داشته باشند
        if hasattr(record, 'extra_data'):
            log_data.update(record.extra_data)
        
        # اضافه کردن exception info اگر وجود داشته باشد
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        # اضافه کردن stack trace برای debug
        if record.levelno >= logging.ERROR:
            import traceback
            log_data['stack_trace'] = traceback.format_stack()
        
        return json.dumps(log_data, ensure_ascii=False, indent=None)


def get_phone_charge_logger() -> logging.Logger:
    """
    دریافت logger مخصوص فروش شارژ
    """
    return logging.getLogger('main.phone_charges')


def log_phone_charge(
    transaction_id: int,
    user_id: int,
    username: str,
    phone_number: str,
    amount: int,
    balance_before: int,
    balance_after: int,
    status: str,
    description: Optional[str] = None,
    request_ip: Optional[str] = None,
    user_agent: Optional[str] = None,
    **kwargs
) -> None:
    """
    ثبت لاگ برای فروش شارژ موفق
    
    Args:
        transaction_id: شناسه تراکنش
        user_id: شناسه کاربر فروشنده
        username: نام کاربری فروشنده
        phone_number: شماره تلفن شارژ شده
        amount: مبلغ شارژ
        balance_before: موجودی قبل از شارژ
        balance_after: موجودی بعد از شارژ
        status: وضعیت تراکنش (success/failed)
        description: توضیحات
        request_ip: IP درخواست‌دهنده
        user_agent: User Agent مرورگر
        **kwargs: فیلدهای اضافی
    """
    logger = get_phone_charge_logger()
    
    log_data = {
        'event_type': 'phone_charge',
        'transaction_id': transaction_id,
        'user_id': user_id,
        'username': username,
        'phone_number': phone_number,
        'amount': amount,
        'balance_before': balance_before,
        'balance_after': balance_after,
        'balance_change': balance_after - balance_before,
        'status': status,
        'description': description,
        'request_ip': request_ip,
        'user_agent': user_agent,
    }
    
    # اضافه کردن فیلدهای اضافی
    log_data.update(kwargs)
    
    # ایجاد LogRecord با extra_data
    record = logging.LogRecord(
        name=logger.name,
        level=logging.INFO,
        pathname='',
        lineno=0,
        msg=f"Phone charge: {username} charged {phone_number} with {amount:,} Rials",
        args=(),
        exc_info=None,
    )
    record.extra_data = log_data
    
    logger.info(record.msg, extra={'extra_data': log_data})


def log_phone_charge_error(
    user_id: int,
    username: str,
    phone_number: str,
    amount: int,
    balance_before: int,
    error_message: str,
    error_type: str = 'insufficient_balance',
    request_ip: Optional[str] = None,
    user_agent: Optional[str] = None,
    **kwargs
) -> None:
    """
    ثبت لاگ برای فروش شارژ ناموفق
    
    Args:
        user_id: شناسه کاربر فروشنده
        username: نام کاربری فروشنده
        phone_number: شماره تلفن مورد نظر برای شارژ
        amount: مبلغ شارژ درخواستی
        balance_before: موجودی قبل از تلاش شارژ
        error_message: پیام خطا
        error_type: نوع خطا (insufficient_balance, validation_error, etc.)
        request_ip: IP درخواست‌دهنده
        user_agent: User Agent مرورگر
        **kwargs: فیلدهای اضافی
    """
    logger = get_phone_charge_logger()
    
    log_data = {
        'event_type': 'phone_charge_failed',
        'user_id': user_id,
        'username': username,
        'phone_number': phone_number,
        'amount': amount,
        'balance_before': balance_before,
        'error_type': error_type,
        'error_message': error_message,
        'request_ip': request_ip,
        'user_agent': user_agent,
    }
    
    # اضافه کردن فیلدهای اضافی
    log_data.update(kwargs)
    
    # ایجاد LogRecord با extra_data
    record = logging.LogRecord(
        name=logger.name,
        level=logging.WARNING,
        pathname='',
        lineno=0,
        msg=f"Phone charge failed: {username} failed to charge {phone_number} with {amount:,} Rials - {error_message}",
        args=(),
        exc_info=None,
    )
    record.extra_data = log_data
    
    logger.warning(record.msg, extra={'extra_data': log_data})

