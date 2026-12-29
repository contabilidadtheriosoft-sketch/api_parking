from django.contrib import admin
from .models import *

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'email', 'phone_1', 'block', 'company', 'opening_balance')
    list_filter = ('block', 'company')
    search_fields = ('business_name', 'email', 'phone_1')
    list_per_page = 20

    actions = ['unblock_branches', 'block_branches']

    @admin.action(description="Desbloquear sucursales seleccionadas")
    def unblock_branches(self, request, queryset):
        queryset.update(block=False)

    @admin.action(description="Bloquear sucursales seleccionadas")
    def block_branches(self, request, queryset):
        queryset.update(block=True)

@admin.register(Resolution)
class ResolutionAdmin(admin.ModelAdmin):
    list_display = (
        'prefix', 
        'resolution', 
        'get_resolution_type_document_name',
        'resolution_date', 
        'date_from', 
        'date_to',
        'branch'
    )
    list_filter = ('resolution_date', 'date_from', 'date_to', 'branch')
    search_fields = ('prefix', 'resolution')
    # readonly_fields = ('technical_key', 'generated_to_date')

    def get_resolution_type_document_name(self, obj):
        return obj.type_document.name

    get_resolution_type_document_name.short_description = 'Tipo de documento'


@admin.register(License)
class LicenseAdmin(admin.ModelAdmin):
    list_display = ('name', 'qty_docs_invoice', 'qty_docs_payroll', 'qty_docs_radian', 'users', 'period', 'start_date', 'branch')
    list_filter = ('start_date', 'branch')
    search_fields = ('name',)
    readonly_fields = ('start_date',)
