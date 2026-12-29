from django.contrib import admin

from vehicle.models import Vehicle


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "plate",
        "vehicle_type",
        "branch",
        "created_at",
    )
    list_filter = (
        "vehicle_type",
        "branch",
    )
    search_fields = (
        "plate",
        "branch__business_name",
    )
    list_select_related = ("branch",)
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)