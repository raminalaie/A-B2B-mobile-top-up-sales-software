from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe

from .models import User, Wallet


class CreditRequestInline(admin.TabularInline):
    """
    Inline admin برای نمایش درخواست‌های افزایش اعتبار (CreditRequest) مربوط به هر Wallet
    """
    from main.models import CreditRequest
    
    model = CreditRequest
    extra = 0
    readonly_fields = (
        "id",
        "display_amount",
        "display_status",
        "created_at",
        "approved_at",
        "approved_by",
        "description_preview",
    )
    fields = (
        "id",
        "display_amount",
        "display_status",
        "created_at",
        "approved_at",
        "approved_by",
        "description_preview",
    )
    can_delete = False
    show_change_link = True
    verbose_name = "درخواست افزایش اعتبار"
    verbose_name_plural = "درخواست‌های افزایش اعتبار"
    ordering = ("-created_at",)

    def display_amount(self, obj):
        if obj is None or obj.amount is None:
            return "-"
        formatted_amount = f"{obj.amount:,}"
        return format_html(
            '<span style="font-weight: bold; color: #007bff;">{} ریال</span>',
            formatted_amount
        )
    display_amount.short_description = "مبلغ"

    def display_status(self, obj):
        if obj is None or obj.status is None:
            return "-"
        status_colors = {
            "pending": ("warning", "در انتظار"),
            "approved": ("success", "تأیید شده"),
            "rejected": ("danger", "رد شده"),
        }
        color, text = status_colors.get(obj.status, ("secondary", obj.get_status_display()))
        return format_html(
            '<span class="badge badge-{}" style="padding: 3px 8px; font-size: 11px;">{}</span>',
            color,
            text
        )
    display_status.short_description = "وضعیت"

    def description_preview(self, obj):
        if obj is None:
            return "-"
        if obj.description:
            preview = obj.description[:30] + "..." if len(obj.description) > 30 else obj.description
            return format_html('<span title="{}">{}</span>', obj.description, preview)
        return "-"
    description_preview.short_description = "توضیحات"

    def get_queryset(self, request):
        """
        بهینه‌سازی کوئری برای inline
        """
        qs = super().get_queryset(request)
        return qs.select_related("approved_by").only(
            "id",
            "amount",
            "status",
            "created_at",
            "approved_at",
            "description",
            "approved_by__id",
            "approved_by__username",
        )


class TransactionInline(admin.TabularInline):
    """
    Inline admin برای نمایش تراکنش‌ها (Transaction) مربوط به هر Wallet
    """
    from main.models import Transaction
    
    model = Transaction
    extra = 0
    readonly_fields = (
        "id",
        "display_transaction_type",
        "display_amount",
        "display_balance_change",
        "display_status",
        "phone_number",
        "created_at",
        "description_preview",
    )
    fields = (
        "id",
        "display_transaction_type",
        "display_amount",
        "display_balance_change",
        "display_status",
        "phone_number",
        "created_at",
        "description_preview",
    )
    can_delete = False
    show_change_link = True
    verbose_name = "تراکنش"
    verbose_name_plural = "تراکنش‌ها"
    ordering = ("-created_at",)
    
    def display_transaction_type(self, obj):
        if obj is None or obj.transaction_type is None:
            return "-"
        type_colors = {
            "credit_increase": ("success", "افزایش اعتبار"),
            "phone_charge": ("info", "شارژ شماره"),
            "refund": ("warning", "بازگشت وجه"),
        }
        color, text = type_colors.get(
            obj.transaction_type,
            ("secondary", obj.get_transaction_type_display())
        )
        return format_html(
            '<span class="badge badge-{}" style="padding: 3px 8px; font-size: 11px;">{}</span>',
            color,
            text
        )
    display_transaction_type.short_description = "نوع"
    
    def display_amount(self, obj):
        if obj is None or obj.amount is None:
            return "-"
        formatted_amount = f"{obj.amount:,}"
        return format_html(
            '<span style="font-weight: bold; color: #007bff;">{} ریال</span>',
            formatted_amount
        )
    display_amount.short_description = "مبلغ"
    
    def display_balance_change(self, obj):
        if obj is None:
            return "-"
        # بررسی None بودن balance_before و balance_after
        balance_before = obj.balance_before if obj.balance_before is not None else 0
        balance_after = obj.balance_after if obj.balance_after is not None else 0
        change = balance_after - balance_before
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
    
    def display_status(self, obj):
        if obj is None or obj.status is None:
            return "-"
        status_colors = {
            "success": ("success", "موفق"),
            "failed": ("danger", "ناموفق"),
            "pending": ("warning", "در انتظار"),
        }
        color, text = status_colors.get(
            obj.status,
            ("secondary", obj.get_status_display())
        )
        return format_html(
            '<span class="badge badge-{}" style="padding: 3px 8px; font-size: 11px;">{}</span>',
            color,
            text
        )
    display_status.short_description = "وضعیت"
    
    def description_preview(self, obj):
        if obj is None:
            return "-"
        if obj.description:
            preview = obj.description[:30] + "..." if len(obj.description) > 30 else obj.description
            return format_html('<span title="{}">{}</span>', obj.description, preview)
        return "-"
    description_preview.short_description = "توضیحات"
    
    def get_queryset(self, request):
        """
        بهینه‌سازی کوئری برای inline
        """
        qs = super().get_queryset(request)
        # استفاده از select_related برای foreign key ها
        # نمی‌توانیم از only() استفاده کنیم چون با select_related conflict می‌کند
        return qs.select_related("phone_number", "credit_request", "created_by")


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    UserAdmin با مدیریت صحیح password و قابلیت reset password
    """
    form = UserChangeForm
    add_form = UserCreationForm
    
    list_display = (
        "id",
        "username",
        "email",
        "display_vendor_status",
        "display_active_status",
        "display_staff_status",
        "date_joined",
        "last_login",
        "password_reset_link",
    )
    list_filter = ("is_vendor", "is_active", "is_staff", "is_superuser", "date_joined", "last_login")
    search_fields = ("username", "email", "first_name", "last_name")
    list_per_page = 25
    date_hierarchy = "date_joined"
    ordering = ("-date_joined",)
    
    # Fieldsets برای نمایش کاربر موجود
    fieldsets = (
        (None, {
            "fields": ("username", "password_info")
        }),
        ("اطلاعات شخصی", {
            "fields": ("first_name", "last_name", "email")
        }),
        ("دسترسی‌ها", {
            "fields": ("is_vendor", "is_active", "is_staff", "is_superuser")
        }),
        ("گروه‌ها و دسترسی‌ها", {
            "fields": ("groups", "user_permissions")
        }),
        ("تاریخ‌ها", {
            "fields": ("date_joined", "last_login")
        }),
    )
    
    # Fieldsets برای ایجاد کاربر جدید
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("username", "password1", "password2", "email", "first_name", "last_name"),
        }),
        ("دسترسی‌ها", {
            "fields": ("is_vendor", "is_active", "is_staff", "is_superuser")
        }),
    )
    
    readonly_fields = ("date_joined", "last_login", "password_info")

    def password_info(self, obj):
        """
        نمایش اطلاعات password به جای نمایش مستقیم
        """
        if obj.pk:
            return format_html(
                '<div style="padding: 10px; background-color: #f8f9fa; border-radius: 5px;">'
                '<strong>رمز عبور:</strong> رمز عبور به صورت هش شده ذخیره شده است. '
                'برای تغییر رمز عبور از دکمه "ریست پسورد" در بالا استفاده کنید.'
                '</div>'
            )
        return "پس از ذخیره کاربر، می‌توانید رمز عبور را تغییر دهید."
    password_info.short_description = "اطلاعات رمز عبور"
    password_info.help_text = "رمز عبور به صورت هش شده در دیتابیس ذخیره می‌شود و قابل مشاهده نیست."

    def password_reset_link(self, obj):
        """
        لینک برای ریست پسورد
        """
        if obj.pk:
            url = reverse("admin:accounts_user_password_change", args=[obj.pk])
            return format_html(
                '<a href="{}" class="button" style="padding: 5px 10px; background-color: #007bff; '
                'color: white; text-decoration: none; border-radius: 3px; font-size: 12px;">'
                '🔑 ریست پسورد</a>',
                url
            )
        return "-"
    password_reset_link.short_description = "ریست پسورد"
    password_reset_link.allow_tags = True

    def display_vendor_status(self, obj):
        if obj.is_vendor:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ فروشنده</span>'
            )
        return format_html('<span style="color: gray;">✗</span>')
    display_vendor_status.short_description = "وضعیت فروشنده"

    def display_active_status(self, obj):
        if obj.is_active:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ فعال</span>'
            )
        return format_html('<span style="color: red; font-weight: bold;">✗ غیرفعال</span>')
    display_active_status.short_description = "وضعیت"

    def display_staff_status(self, obj):
        if obj.is_staff:
            return format_html(
                '<span style="color: blue; font-weight: bold;">✓ ادمین</span>'
            )
        return format_html('<span style="color: gray;">✗</span>')
    display_staff_status.short_description = "ادمین"
    
    def get_urls(self):
        """
        اضافه کردن URL برای ریست پسورد
        """
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path(
                '<id>/password/',
                self.admin_site.admin_view(self.user_change_password),
                name='accounts_user_password_change',
            ),
        ]
        return custom_urls + urls
    
    def user_change_password(self, request, id, form_url=''):
        """
        صفحه تغییر رمز عبور - استفاده از متد built-in Django
        """
        from django.contrib.auth.forms import AdminPasswordChangeForm
        from django.contrib import messages
        from django.shortcuts import get_object_or_404, redirect
        from django.template.response import TemplateResponse
        
        user = get_object_or_404(self.get_queryset(request), pk=id)
        if request.method == 'POST':
            form = AdminPasswordChangeForm(user, request.POST)
            if form.is_valid():
                form.save()
                change_message = 'رمز عبور با موفقیت تغییر یافت.'
                self.log_change(request, user, change_message)
                messages.success(request, change_message)
                url = reverse('admin:accounts_user_change', args=[user.pk])
                return redirect(url)
        else:
            form = AdminPasswordChangeForm(user)

        fieldsets = [(None, {'fields': list(form.base_fields)})]
        adminForm = admin.helpers.AdminForm(form, fieldsets, {})

        context = {
            'title': f'تغییر رمز عبور: {user.username}',
            'adminForm': adminForm,
            'form_url': form_url,
            'form': form,
            'is_popup': False,
            'is_popup_var': '_popup',
            'add': True,
            'change': False,
            'has_delete_permission': False,
            'has_change_permission': True,
            'has_absolute_url': False,
            'opts': self.model._meta,
            'original': user,
            'save_as': False,
            'show_save': True,
            **self.admin_site.each_context(request),
        }

        request.current_app = self.admin_site.name

        return TemplateResponse(
            request,
            'admin/auth/user/change_password.html',
            context,
        )


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "display_balance",
        "display_balance_formatted",
        "display_transaction_count",
        "created_at",
        "updated_at",
    )
    list_filter = ("created_at", "updated_at")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("created_at", "updated_at", "display_balance_formatted")
    list_per_page = 25
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    inlines = [CreditRequestInline, TransactionInline]

    def get_queryset(self, request):
        """
        بهینه‌سازی کوئری با استفاده از select_related و prefetch_related برای جلوگیری از N+1 queries
        """
        from django.db.models import Count
        
        qs = super().get_queryset(request)
        return qs.select_related("user").prefetch_related("credit_requests", "transactions")
    fieldsets = (
        ("اطلاعات اصلی", {
            "fields": ("user", "balance", "display_balance_formatted")
        }),
        ("تاریخ‌ها", {
            "fields": ("created_at", "updated_at")
        }),
    )

    def display_balance(self, obj):
        if obj.balance >= 1000000:
            color = "green"
        elif obj.balance >= 500000:
            color = "orange"
        else:
            color = "red"
        formatted_balance = f"{obj.balance:,}"
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            formatted_balance
        )
    display_balance.short_description = "موجودی"

    def display_balance_formatted(self, obj):
        return f"{obj.balance:,} ریال"
    display_balance_formatted.short_description = "موجودی (فرمت شده)"

    def display_transaction_count(self, obj):
        """
        نمایش تعداد تراکنش‌های این Wallet
        شامل درخواست‌های افزایش اعتبار و تراکنش‌های شارژ
        """
        from main.models import Transaction
        
        # تعداد تراکنش‌های Transaction
        transaction_count = Transaction.objects.filter(wallet=obj).count()
        # تعداد درخواست‌های CreditRequest
        credit_request_count = obj.credit_requests.count()
        total = transaction_count + credit_request_count
        
        if total > 0:
            return format_html(
                '<span style="color: #007bff; font-weight: bold;">{} تراکنش</span> '
                '<span style="color: gray; font-size: 11px;">({} درخواست + {} تراکنش)</span>',
                total,
                credit_request_count,
                transaction_count
            )
        return format_html('<span style="color: gray;">بدون تراکنش</span>')
    display_transaction_count.short_description = "تعداد تراکنش‌ها"


