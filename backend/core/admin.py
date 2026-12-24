from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Tenant, User
from core.models import Plan


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'created_at')
    search_fields = ('name',)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('email', 'full_name', 'phone', 'tenant', 'is_staff')
    list_filter = ('is_staff', 'is_active', 'tenant')
    search_fields = ('email', 'full_name', 'phone')
    ordering = ('email',)

    fieldsets = UserAdmin.fieldsets + (
        ('اطلاعات اضافی', {'fields': ('full_name', 'phone', 'tenant')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('اطلاعات اضافی', {'fields': ('email', 'full_name', 'phone', 'tenant')}),
    )

@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('slug', 'name', 'price_irr', 'max_users', 'max_leads', 'is_active', 'sort_order')
    list_filter = ('is_active',)
    search_fields = ('slug', 'name')
    ordering = ('sort_order',)
    readonly_fields = ('created_at', 'updated_at')