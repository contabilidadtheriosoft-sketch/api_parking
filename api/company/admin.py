from django.contrib import admin
from .models import Company, License, Software


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = (
        "business_name",
        "documentI",
        "municipality",
        "type_organization",
        "type_regime",
        "phone",
        "email",
        "production",
        "production_account",
    )
    list_filter = (
        "municipality",
        "type_organization",
        "type_regime",
        "production",
        "production_account",
    )
    search_fields = ("business_name", "documentI", "email", "phone")
    readonly_fields = ("token",)
    list_per_page = 20


@admin.register(Software)
class SoftwareAdmin(admin.ModelAdmin):
    list_display = ("id_software", "pin", "company")
    search_fields = ("id_software", "company__business_name")
    list_filter = ("company",)
    list_per_page = 20


@admin.register(License)
class LicenseAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "users", "created")
    list_filter = ("company", "created")
    search_fields = ("name", "company__business_name")
    list_per_page = 20