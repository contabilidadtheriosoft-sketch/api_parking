from django.contrib import admin
from django.utils.html import format_html
from django.contrib.admin.filters import DateFieldListFilter
from .models import Customer

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'identification_number', 'phone', 'email', 'type_document_identification', 'company')
    search_fields = ('name', 'identification_number', 'email')
    list_filter = ('type_document_identification', 'type_organization', 'type_regime', 'company')
    ordering = ('name',)
    list_per_page = 20

    fieldsets = (
        ('Datos Generales', {
            'fields': ('name', 'identification_number', 'email', 'phone')
        }),
        ('Clasificación', {
            'fields': ('type_document_identification', 'type_organization','type_liability', 'type_regime', 'company')
        }),
        ('Ubicación (si aplica)', {
            'fields': ('municipality', 'address'),
            'classes': ('collapse',)
        }),
    )