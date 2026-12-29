from django.contrib import admin

from parkingsession.models import ParkingRate, ParkingSession


@admin.register(ParkingRate)
class ParkingRateAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "branch",
        "vehicle_type",
        "name",
        "billing_mode",
        "rate_amount",
        "fraction_minutes",
        "grace_minutes",
        "round_to",
        "is_active",
    )
    list_filter = ("branch", "vehicle_type", "billing_mode", "is_active")
    search_fields = ("name", "branch__business_name")
    list_select_related = ("branch",)


@admin.register(ParkingSession)
class ParkingSessionAdmin(admin.ModelAdmin):
    list_display = (
        "ticket_code",
        "plate",
        "vehicle_type",
        "session_type",
        "status",
        "branch",
        "entry_at",
        "exit_at",
        "duration_seconds_display",
        "amount_due",
        "amount_paid",
    )
    list_filter = (
        "status",
        "session_type",
        "vehicle_type",
        "branch",
    )
    search_fields = (
        "ticket_code",
        "plate",
        "branch__business_name",
        "vehicle__plate",
    )
    list_select_related = (
        "branch",
        "vehicle",
        "employee_entry",
        "employee_exit",
    )
    readonly_fields = (
        "ticket_code",
        "created_at",
        "updated_at",
        "duration_seconds_display",
    )
    ordering = ("-entry_at",)

    @admin.display(description="Duración (s)")
    def duration_seconds_display(self, obj: ParkingSession) -> int:
        return obj.duration_seconds