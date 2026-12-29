from django.contrib import admin
from .models import Role, Employee


class SalaryRangeFilter(admin.SimpleListFilter):
    title = "Rango salarial"
    parameter_name = "salary_range"

    def lookups(self, request, model_admin):
        return (
            ("0_1m", "Hasta 1M"),
            ("1m_3m", "1M – 3M"),
            ("3m_6m", "3M – 6M"),
            ("6m_plus", "Más de 6M"),
        )

    def queryset(self, request, queryset):
        value = self.value()
        if value == "0_1m":
            return queryset.filter(salary__lte=1_000_000)
        if value == "1m_3m":
            return queryset.filter(salary__gt=1_000_000, salary__lte=3_000_000)
        if value == "3m_6m":
            return queryset.filter(salary__gt=3_000_000, salary__lte=6_000_000)
        if value == "6m_plus":
            return queryset.filter(salary__gt=6_000_000)
        return queryset


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "name")
    search_fields = ("name",)
    ordering = ("name",)
    list_per_page = 20


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "identification_number",
        "full_name",
        "email",
        "role",
        "branch",
        "active",
        "salary",
    )
    list_filter = ("role", "branch", "active", SalaryRangeFilter)
    search_fields = (
        "first_name",
        "surname",
        "second_surname",
        "email",
        "identification_number",
    )
    list_editable = ("active",)
    ordering = ("-id",)
    list_per_page = 25

    fieldsets = (
        (
            "Información personal",
            {
                "fields": (
                    "first_name",
                    "middle_name",
                    "surname",
                    "second_surname",
                    "identification_number",
                    "email",
                    "phone",
                    "address",
                    "municipality",
                )
            },
        ),
        (
            "Información contractual",
            {
                "fields": (
                    "role",
                    "branch",
                    "type_worker",
                    "sub_type_worker",
                    "payroll_type_document_identification",
                    "type_contract",
                    "high_risk_pension",
                    "integral_salarary",
                    "salary",
                    "active",
                    "admision_date",
                )
            },
        ),
        (
            "Credenciales de acceso",
            {
                "fields": ("user", "psswd", "create_box"),
                "classes": ("collapse",),
            },
        ),
    )

    @admin.display(description="Nombre completo")
    def full_name(self, obj):
        return (
            f"{obj.first_name} {obj.middle_name or ''} "
            f"{obj.surname} {obj.second_surname or ''}"
        ).strip()


# @admin.register(Movement_History)
# class MovementHistoryAdmin(admin.ModelAdmin):
#     list_display = ('id', 'action', 'branch', 'formatted_date', 'formatted_time', 'view_employee_data', 'view_employee_action')
#     list_filter = ('action', 'branch', ('date', DateFieldListFilter))
#     readonly_fields = ('employee', 'employee_action', 'date', 'time', 'action', 'branch')
#     ordering = ('-date', '-time')
#     list_per_page = 30

#     def formatted_date(self, obj):
#         return obj.date.strftime("%d/%m/%Y")
#     formatted_date.short_description = "Fecha"

#     def formatted_time(self, obj):
#         return obj.time.strftime("%H:%M:%S")
#     formatted_time.short_description = "Hora"

#     def view_employee_data(self, obj):
#         return format_html(f"{obj.employee.get('first_name')} {obj.employee.get('surname')}")
#     view_employee_data.short_description = "Empleado afectado"

#     def view_employee_action(self, obj):
#         return format_html(f"{obj.employee_action.get('first_name')} {obj.employee_action.get('surname')}")
#     view_employee_action.short_description = "Acción realizada por"


# @admin.register(Payroll)
# class PayrollAdmin(admin.ModelAdmin):
#     list_display = (
#         'id',
#         'employee',
#         'number',
#         'payroll_period',
#         'total_payroll',
#         'state',
#         'has_dian_files',
#     )

#     search_fields = (
#         'employee__first_name',
#         'employee__surname',
#         'employee__identification_number',
#         'cune',
#     )

#     list_filter = (
#         'state',
#         'employee__branch',
#     )

#     ordering = ('-id',)
#     list_per_page = 25

#     readonly_fields = (
#         'employee',
#         'number',
#         'cune',
#         'state',
#         'dian_links',
#         'formatted_payroll',
#     )

#     fieldsets = (
#         (None, {
#             'fields': ('employee', 'number', 'state', 'cune')
#         }),
#         ('Archivos DIAN', {
#             'fields': ('dian_links',),
#         }),
#         ('Detalle completo de la nómina (JSON)', {
#             'fields': ('formatted_payroll',),
#             'classes': ('collapse',),
#         }),
#     )

#     # ─────────────────────────────
#     # Helpers visuales
#     # ─────────────────────────────

#     def payroll_period(self, obj):
#         period = obj.payroll.get('period', {})
#         return f"{period.get('settlement_start_date', '-') } → {period.get('settlement_end_date', '-')}"
#     payroll_period.short_description = "Periodo"

#     def total_payroll(self, obj):
#         accrued = obj.payroll.get('accrued', {})
#         return accrued.get('accrued_total', '-')
#     total_payroll.short_description = "Total Nómina"

#     def has_dian_files(self, obj):
#         if obj.urlpayrollxml or obj.urlpayrollpdf:
#             return "✅"
#         return "❌"
#     has_dian_files.short_description = "DIAN"
#     has_dian_files.admin_order_field = 'state'

#     def dian_links(self, obj):
#         links = []

#         if obj.urlpayrollpdf:
#             links.append(
#                 format_html(
#                     '<a href="{}" target="_blank">📄 PDF</a>',
#                     obj.urlpayrollpdf
#                 )
#             )

#         if obj.urlpayrollxml:
#             links.append(
#                 format_html(
#                     '<a href="{}" target="_blank">🧾 XML</a>',
#                     obj.urlpayrollxml
#                 )
#             )

#         if obj.urlpayrollattached:
#             links.append(
#                 format_html(
#                     '<a href="{}" target="_blank">📎 Attached</a>',
#                     obj.urlpayrollattached
#                 )
#             )

#         return format_html(" | ".join(links)) if links else "-"
#     dian_links.short_description = "Documentos DIAN"

#     def formatted_payroll(self, obj):
#         return format_html(
#             "<pre style='white-space: pre-wrap; font-size: 12px'>{}</pre>",
#             obj.payroll
#         )
#     formatted_payroll.short_description = "JSON Nómina"



# @admin.register(Payment)
# class PaymentAdmin(admin.ModelAdmin):
#     list_display = ('id', 'employee', 'payment_method', 'bank_name', 'account_type', 'account_number')
#     search_fields = ('employee__first_name', 'employee__last_name', 'bank_name', 'account_number')
#     list_filter = ('payment_method', 'bank_name', 'account_type')