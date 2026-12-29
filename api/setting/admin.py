from django.contrib import admin
from .models import (
    Type_Document_Identification,
    Type_Organization,
    Type_Regime,
    Type_Liability,
    Municipality,
    Type_Worker,
    Type_Contract,
    Sub_Type_Worker,
    Paymenth_Form,
    Paymenth_Method,
    Unit_Measures,
    Type_Document,
    Bank,
    Account_Type,
)

# 🔹 Admin genérico para modelos simples con código y nombre
class SimpleCodeNameAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("name",)
    ordering = ("code",)
    list_per_page = 25
    fields = ("code", "name")


admin.site.register(Type_Document_Identification, SimpleCodeNameAdmin)
admin.site.register(Type_Organization, SimpleCodeNameAdmin)
admin.site.register(Type_Regime, SimpleCodeNameAdmin)
admin.site.register(Type_Liability, SimpleCodeNameAdmin)
admin.site.register(Municipality, SimpleCodeNameAdmin)
admin.site.register(Type_Worker, SimpleCodeNameAdmin)
admin.site.register(Type_Contract, SimpleCodeNameAdmin)
admin.site.register(Sub_Type_Worker, SimpleCodeNameAdmin)
admin.site.register(Paymenth_Form, SimpleCodeNameAdmin)
admin.site.register(Paymenth_Method, SimpleCodeNameAdmin)
admin.site.register(Unit_Measures, SimpleCodeNameAdmin)
admin.site.register(Type_Document, SimpleCodeNameAdmin)
admin.site.register(Bank, SimpleCodeNameAdmin)
admin.site.register(Account_Type, SimpleCodeNameAdmin)
