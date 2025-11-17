"""
Serializer برای شارژ شماره تلفن
"""

from rest_framework import serializers

from main.models import PhoneNumber, Transaction
from main.services import WalletService
from main.utils.logging import log_phone_charge, log_phone_charge_error


class PhoneChargeSerializer(serializers.Serializer):
    """
    Serializer برای شارژ شماره تلفن
    """
    phone_number = serializers.CharField(
        max_length=20,
        required=True,
        help_text="شماره تلفن برای شارژ (مثلاً 09123456789)",
    )
    amount = serializers.IntegerField(
        required=True,
        min_value=1,
        help_text="مبلغ شارژ به ریال",
    )
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=500,
        help_text="توضیحات اختیاری",
    )

    def validate_amount(self, value: int) -> int:
        """
        اعتبارسنجی مبلغ شارژ
        """
        if value <= 0:
            raise serializers.ValidationError("مبلغ شارژ باید بزرگ‌تر از صفر باشد.")
        
        # محدودیت حداکثر مبلغ (اختیاری)
        max_amount = 10000000  # 10 میلیون ریال
        if value > max_amount:
            raise serializers.ValidationError(
                f"مبلغ شارژ نمی‌تواند بیشتر از {max_amount:,} ریال باشد."
            )
        
        return value

    def validate_phone_number(self, value: str) -> str:
        """
        اعتبارسنجی شماره تلفن
        """
        # حذف فاصله‌ها و کاراکترهای اضافی
        cleaned = "".join(filter(str.isdigit, value))
        
        if not cleaned:
            raise serializers.ValidationError("شماره تلفن نامعتبر است.")
        
        if len(cleaned) < 10 or len(cleaned) > 15:
            raise serializers.ValidationError(
                "شماره تلفن باید بین 10 تا 15 رقم باشد."
            )
        
        return cleaned

    def create(self, validated_data):
        """
        انجام عملیات شارژ
        """
        request = self.context["request"]
        user = request.user

        # بررسی اینکه کاربر فروشنده است
        if not getattr(user, "is_vendor", False):
            raise serializers.ValidationError(
                "فقط فروشنده‌ها می‌توانند شماره تلفن شارژ کنند."
            )

        # دریافت Wallet کاربر
        try:
            wallet = user.wallet
        except AttributeError:
            raise serializers.ValidationError("برای این کاربر ولت تعریف نشده است.")

        # دریافت اطلاعات درخواست برای لاگ
        request = self.context.get("request")
        request_ip = None
        user_agent = None
        if request:
            request_ip = self._get_client_ip(request)
            user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        # انجام شارژ با استفاده از WalletService
        try:
            transaction_obj, phone_obj = WalletService.charge_phone(
                wallet=wallet,
                phone_number=validated_data["phone_number"],
                amount=validated_data["amount"],
                user=user,
                description=validated_data.get("description"),
            )
            
            # ثبت لاگ فروش شارژ موفق (در Serializer برای دسترسی به request)
            try:
                log_phone_charge(
                    transaction_id=transaction_obj.id,
                    user_id=user.id,
                    username=user.username,
                    phone_number=phone_obj.number,
                    amount=transaction_obj.amount,
                    balance_before=transaction_obj.balance_before,
                    balance_after=transaction_obj.balance_after,
                    status='success',
                    description=validated_data.get("description"),
                    request_ip=request_ip,
                    user_agent=user_agent,
                )
            except Exception as log_error:
                # اگر لاگ‌گیری خطا داد، نباید عملیات اصلی را مختل کند
                import logging
                logging.getLogger('main.serializers').error(
                    f"خطا در ثبت لاگ فروش شارژ: {str(log_error)}"
                )
            
            # بازگرداندن اطلاعات تراکنش
            return {
                "transaction_id": transaction_obj.id,
                "phone_number": phone_obj.number,
                "amount": transaction_obj.amount,
                "balance_before": transaction_obj.balance_before,
                "balance_after": transaction_obj.balance_after,
                "status": transaction_obj.get_status_display(),
            }
        except ValueError as e:
            # خطای موجودی ناکافی - ثبت تراکنش ناموفق
            from django.db import transaction as db_transaction
            from main.models import Transaction, PhoneNumber
            
            error_msg = str(e)
            phone_number_clean = "".join(filter(str.isdigit, validated_data["phone_number"]))
            
            # به‌روزرسانی موجودی برای balance_before دقیق
            wallet.refresh_from_db()
            balance_before = wallet.balance
            
            # ثبت تراکنش ناموفق در transaction جداگانه
            failed_transaction = None
            with db_transaction.atomic():
                phone_obj, _ = PhoneNumber.objects.get_or_create(number=phone_number_clean)
                
                failed_transaction = Transaction.objects.create(
                    wallet=wallet,
                    transaction_type=Transaction.TransactionType.PHONE_CHARGE,
                    amount=validated_data["amount"],
                    balance_before=balance_before,
                    balance_after=balance_before,  # موجودی تغییر نکرده
                    status=Transaction.Status.FAILED,
                    phone_number=phone_obj,
                    description=validated_data.get("description") or f"شارژ شماره {phone_obj.number} (ناموفق - موجودی ناکافی)",
                    created_by=user,
                    error_message=error_msg
                )
            
            # ثبت لاگ فروش شارژ ناموفق
            try:
                log_phone_charge_error(
                    user_id=user.id,
                    username=user.username,
                    phone_number=phone_number_clean,
                    amount=validated_data["amount"],
                    balance_before=balance_before,
                    error_message=error_msg,
                    error_type='insufficient_balance',
                    request_ip=request_ip,
                    user_agent=user_agent,
                    transaction_id=failed_transaction.id if failed_transaction else None,
                )
            except Exception as log_error:
                # اگر لاگ‌گیری خطا داد، نباید عملیات اصلی را مختل کند
                import logging
                logging.getLogger('main.serializers').error(
                    f"خطا در ثبت لاگ فروش شارژ ناموفق: {str(log_error)}"
                )
            
            raise serializers.ValidationError(error_msg)
        except Exception as e:
            # سایر خطاها - ثبت لاگ خطا
            try:
                wallet.refresh_from_db()
                log_phone_charge_error(
                    user_id=user.id,
                    username=user.username,
                    phone_number=validated_data.get("phone_number", ""),
                    amount=validated_data.get("amount", 0),
                    balance_before=wallet.balance,
                    error_message=str(e),
                    error_type='system_error',
                    request_ip=request_ip,
                    user_agent=user_agent,
                )
            except Exception as log_error:
                import logging
                logging.getLogger('main.serializers').error(
                    f"خطا در ثبت لاگ خطای سیستم: {str(log_error)}"
                )
            
            raise serializers.ValidationError(f"خطا در انجام شارژ: {str(e)}")
    
    def _get_client_ip(self, request):
        """
        دریافت IP واقعی کلاینت از request
        """
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class PhoneChargeResponseSerializer(serializers.Serializer):
    """
    Serializer برای پاسخ API شارژ
    """
    transaction_id = serializers.IntegerField()
    phone_number = serializers.CharField()
    amount = serializers.IntegerField()
    balance_before = serializers.IntegerField()
    balance_after = serializers.IntegerField()
    status = serializers.CharField()


class TransactionListSerializer(serializers.ModelSerializer):
    """
    Serializer برای لیست تراکنش‌ها
    """
    transaction_type_display = serializers.CharField(
        source="get_transaction_type_display",
        read_only=True
    )
    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True
    )
    phone_number_str = serializers.CharField(
        source="phone_number.number",
        read_only=True,
        allow_null=True
    )
    wallet_user = serializers.CharField(
        source="wallet.user.username",
        read_only=True
    )

    class Meta:
        model = Transaction
        fields = (
            "id",
            "transaction_type",
            "transaction_type_display",
            "amount",
            "balance_before",
            "balance_after",
            "status",
            "status_display",
            "phone_number_str",
            "wallet_user",
            "description",
            "created_at",
        )
        read_only_fields = fields

