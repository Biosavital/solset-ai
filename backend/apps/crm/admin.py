from django.contrib import admin
from .models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'contact_name', 'phone', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'contact_name', 'phone')