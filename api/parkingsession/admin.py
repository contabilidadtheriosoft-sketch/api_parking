from django.contrib import admin

from parkingsession.models import ParkingSession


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
        "duration_minutes_display",
        "amount_due",
        "amount_paid",
    )
    list_filter = (
        "status",
        "session_type",
        "vehicle_type",
        "branch",
        "entry_at",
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
        "duration_minutes_display",
    )
    date_hierarchy = "entry_at"
    ordering = ("-entry_at",)

    fieldsets = (
        (
            "Identificación",
            {
                "fields": (
                    "ticket_code",
                    "branch",
                    "vehicle",
                    "session_type",
                    "plate",
                    "vehicle_type",
                    "status",
                )
            },
        ),
        (
            "Tiempos y Operación",
            {
                "fields": (
                    "entry_at",
                    "exit_at",
                    "duration_minutes_display",
                    "employee_entry",
                    "employee_exit",
                    "notes",
                )
            },
        ),
        (
            "Cobro",
            {
                "fields": (
                    "amount_due",
                    "amount_paid",
                )
            },
        ),
        (
            "Auditoría",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    @admin.display(description="Duración (min)")
    def duration_minutes_display(self, obj: ParkingSession) -> int:
        return obj.duration_minutes