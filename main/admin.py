from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html

from .models import CreditRequest, PhoneNumber, Transaction
from .services import WalletService


@admin.register(CreditRequest)
class CreditRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "wallet_user",
        "display_amount",
        "display_status",
        "created_at",
        "approved_at",
        "approved_by",
        "description_preview",
    )
    list_filter = ("status", "created_at", "approved_at", "approved_by")
    search_fields = ("wallet__user__username", "wallet__user__email", "description")
    readonly_fields = (
        "created_at",
        "updated_at",
        "approved_at",
        "approved_by",
        "display_status_colored",
    )
    actions = ("approve_requests", "reject_requests")
    list_per_page = 25
    date_hierarchy = "created_at"
    ordering = ("-created_at",)

    def get_queryset(self, request):
        """
        بهینه‌سازی کوئری با استفاده از select_related برای جلوگیری از N+1 queries
        """
        qs = super().get_queryset(request)
        return qs.select_related(
            "wallet",           # ForeignKey به Wallet
            "wallet__user",     # OneToOneField از Wallet به User
            "approved_by",       # ForeignKey به User (تأییدکننده)
        ).only(
            "id",
            "amount",
            "status",
            "created_at",
            "approved_at",
            "description",
            "wallet__id",
            "wallet__user__username",
            "wallet__user__email",
            "approved_by__id",
            "approved_by__username",
        )
    fieldsets = (
        ("اطلاعات اصلی", {
            "fields": ("wallet", "amount", "status", "display_status_colored")
        }),
        ("توضیحات", {
            "fields": ("description",)
        }),
        ("اطلاعات تأیید", {
            "fields": ("approved_at", "approved_by"),
            "classes": ("collapse",)
        }),
        ("تاریخ‌ها", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )

    def wallet_user(self, obj):
        return obj.wallet.user.username
    wallet_user.short_description = "کاربر"

    def display_amount(self, obj):
        formatted_amount = f"{obj.amount:,}"
        return format_html(
            '<span style="font-weight: bold; color: #007bff;">{} ریال</span>',
            formatted_amount
        )
    display_amount.short_description = "مبلغ"

    def display_status(self, obj):
        status_colors = {
            CreditRequest.Status.PENDING: ("warning", "در انتظار"),
            CreditRequest.Status.APPROVED: ("success", "تأیید شده"),
            CreditRequest.Status.REJECTED: ("danger", "رد شده"),
        }
        color, text = status_colors.get(obj.status, ("secondary", obj.get_status_display()))
        return format_html(
            '<span class="badge badge-{}" style="padding: 5px 10px; font-size: 12px;">{}</span>',
            color,
            text
        )
    display_status.short_description = "وضعیت"

    def display_status_colored(self, obj):
        return self.display_status(obj)
    display_status_colored.short_description = "وضعیت (رنگی)"

    def description_preview(self, obj):
        if obj.description:
            preview = obj.description[:50] + "..." if len(obj.description) > 50 else obj.description
            return format_html('<span title="{}">{}</span>', obj.description, preview)
        return "-"
    description_preview.short_description = "توضیحات"

    @admin.action(description="تأیید درخواست‌های انتخاب شده و افزایش اعتبار فروشنده")
    def approve_requests(self, request, queryset):

        from django.utils import timezone as tz
        from main.services import WalletService
        
        pending_requests = queryset.filter(
            status=CreditRequest.Status.PENDING
        ).select_related("wallet", "wallet__user")
        
        credit_requests_to_update = []
        approved_count = 0
        failed_count = 0
        now = tz.now()
        
        for credit_request in pending_requests:
            try:
                # استفاده از WalletService برای افزایش موجودی و ثبت تراکنش
                WalletService.increase_balance(
                    wallet=credit_request.wallet,
                    amount=credit_request.amount,
                    credit_request=credit_request,
                    user=request.user,
                    description=f"تأیید درخواست #{credit_request.id}",
                )
                
                # به‌روزرسانی وضعیت درخواست
                credit_request.status = CreditRequest.Status.APPROVED
                credit_request.approved_at = now
                credit_request.approved_by = request.user
                credit_request.updated_at = now
                credit_requests_to_update.append(credit_request)
                approved_count += 1
                
            except Exception as e:
                failed_count += 1
                self.message_user(
                    request,
                    f"خطا در تأیید درخواست #{credit_request.id}: {str(e)}",
                    level="error"
                )

        # Bulk update برای بهینه‌سازی
        if credit_requests_to_update:
            CreditRequest.objects.bulk_update(
                credit_requests_to_update,
                ["status", "approved_at", "approved_by", "updated_at"],
                batch_size=100
            )
        
        self.message_user(
            request,
            f"تعداد {approved_count} درخواست با موفقیت تأیید شد."
            + (f" {failed_count} درخواست ناموفق بود." if failed_count > 0 else ""),
        )

    @admin.action(description="رد کردن درخواست‌های انتخاب شده")
    def reject_requests(self, request, queryset):
        """
        تمام درخواست‌های در وضعیت pending را به وضعیت rejected تغییر می‌دهد.
        """
        queryset.filter(status=CreditRequest.Status.PENDING).update(
            status=CreditRequest.Status.REJECTED,
            updated_at=timezone.now(),
        )


@admin.register(PhoneNumber)
class PhoneNumberAdmin(admin.ModelAdmin):
    """
    Admin panel برای مدیریت شماره‌های تلفن
    """
    list_display = (
        "id",
        "number",
        "display_transaction_count",
        "created_at",
        "updated_at",
    )
    list_filter = ("created_at", "updated_at")
    search_fields = ("number",)
    readonly_fields = ("created_at", "updated_at", "display_transaction_count")
    list_per_page = 25
    date_hierarchy = "created_at"
    ordering = ("-created_at",)

    def get_queryset(self, request):
        """
        بهینه‌سازی کوئری
        """
        from django.db.models import Count
        qs = super().get_queryset(request)
        return qs.annotate(transaction_count=Count("transactions"))

    def display_transaction_count(self, obj):
        """
        نمایش تعداد تراکنش‌های این شماره تلفن
        """
        count = getattr(obj, "transaction_count", None)
        if count is None:
            count = obj.transactions.count()
        
        if count > 0:
            return format_html(
                '<span style="color: #007bff; font-weight: bold;">{} تراکنش</span>',
                count
            )
        return format_html('<span style="color: gray;">بدون تراکنش</span>')
    display_transaction_count.short_description = "تعداد تراکنش‌ها"


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """
    Admin panel برای مدیریت تراکنش‌ها
    """
    list_display = (
        "id",
        "wallet_user",
        "display_transaction_type",
        "display_amount",
        "display_balance_change",
        "display_status",
        "phone_number",
        "created_at",
    )
    list_filter = (
        "transaction_type",
        "status",
        "created_at",
    )
    search_fields = (
        "wallet__user__username",
        "wallet__user__email",
        "phone_number__number",
        "description",
    )
    readonly_fields = (
        "id",
        "wallet",
        "transaction_type",
        "amount",
        "balance_before",
        "balance_after",
        "status",
        "phone_number",
        "credit_request",
        "description",
        "created_by",
        "created_at",
        "error_message",
        "display_balance_change",
        "display_effective_amount",
    )
    list_per_page = 50
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    
    fieldsets = (
        ("اطلاعات اصلی", {
            "fields": (
                "wallet",
                "transaction_type",
                "amount",
                "display_effective_amount",
            )
        }),
        ("موجودی", {
            "fields": (
                "balance_before",
                "balance_after",
                "display_balance_change",
            )
        }),
        ("وضعیت", {
            "fields": ("status", "error_message")
        }),
        ("اطلاعات مرتبط", {
            "fields": ("phone_number", "credit_request", "created_by")
        }),
        ("توضیحات", {
            "fields": ("description",)
        }),
        ("تاریخ‌ها", {
            "fields": ("created_at",)
        }),
    )

    def get_queryset(self, request):
        """
        بهینه‌سازی کوئری
        """
        qs = super().get_queryset(request)
        return qs.select_related(
            "wallet",
            "wallet__user",
            "phone_number",
            "credit_request",
            "created_by"
        )

    def wallet_user(self, obj):
        return obj.wallet.user.username
    wallet_user.short_description = "کاربر"

    def display_transaction_type(self, obj):
        type_colors = {
            Transaction.TransactionType.CREDIT_INCREASE: ("success", "افزایش اعتبار"),
            Transaction.TransactionType.PHONE_CHARGE: ("info", "شارژ شماره"),
            Transaction.TransactionType.REFUND: ("warning", "بازگشت وجه"),
        }
        color, text = type_colors.get(
            obj.transaction_type,
            ("secondary", obj.get_transaction_type_display())
        )
        return format_html(
            '<span class="badge badge-{}" style="padding: 5px 10px; font-size: 12px;">{}</span>',
            color,
            text
        )
    display_transaction_type.short_description = "نوع"

    def display_amount(self, obj):
        formatted_amount = f"{obj.amount:,}"
        return format_html(
            '<span style="font-weight: bold; color: #007bff;">{} ریال</span>',
            formatted_amount
        )
    display_amount.short_description = "مبلغ"

    def display_balance_change(self, obj):
        """
        نمایش تغییر موجودی
        """
        change = obj.balance_after - obj.balance_before
        if change > 0:
            color = "green"
            sign = "+"
        elif change < 0:
            color = "red"
            sign = ""
        else:
            color = "gray"
            sign = ""
        
        formatted_change = f"{change:,}"
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}{} ریال</span>',
            color,
            sign,
            formatted_change
        )
    display_balance_change.short_description = "تغییر موجودی"

    def display_effective_amount(self, obj):
        """
        نمایش مبلغ مؤثر
        """
        effective = obj.get_effective_amount()
        formatted = f"{effective:+,}"
        return format_html(
            '<span style="font-weight: bold;">{} ریال</span>',
            formatted
        )
    display_effective_amount.short_description = "مبلغ مؤثر"

    def display_status(self, obj):
        status_colors = {
            Transaction.Status.SUCCESS: ("success", "موفق"),
            Transaction.Status.FAILED: ("danger", "ناموفق"),
            Transaction.Status.PENDING: ("warning", "در انتظار"),
        }
        color, text = status_colors.get(
            obj.status,
            ("secondary", obj.get_status_display())
        )
        return format_html(
            '<span class="badge badge-{}" style="padding: 5px 10px; font-size: 12px;">{}</span>',
            color,
            text
        )
    display_status.short_description = "وضعیت"

    def has_add_permission(self, request):
        """
        غیرفعال کردن ایجاد دستی تراکنش
        تراکنش‌ها باید فقط از طریق API ایجاد شوند.
        """
        return False

    def has_change_permission(self, request, obj=None):
        """
        غیرفعال کردن ویرایش تراکنش‌ها
        تراکنش‌ها immutable هستند.
        """
        return False
