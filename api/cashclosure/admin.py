from decimal import Decimal

from django.contrib import admin, messages
from django.db.models import Max
from django.utils import timezone
from django.utils.html import format_html

from .models import CashClosure, CashClosureStatus, ShiftName


def _fmt_money(value) -> str:
    val = Decimal(str(value or "0.00"))
    return f"${val:,.2f}"


@admin.register(CashClosure)
class CashClosureAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "branch",
        "shift_badge",
        "status_badge",
        "folio_range_display",
        "reset_folio_on_next_shift",
        "opening_balance_fmt",
        "total_collected_fmt",
        "expected_cash_fmt",
        "declared_cash_fmt",
        "difference_badge",
        "tickets_summary",
        "opened_at",
    )
    list_filter = (
        "status",
        "shift_name",
        "reset_folio_on_next_shift",
        "branch",
        ("opened_at", admin.DateFieldListFilter),
    )
    search_fields = (
        "id",
        "shift_label",
        "notes",
        "branch__business_name",
        "employee_open__first_name",
        "employee_open__last_name",
        "employee_close__first_name",
        "employee_close__last_name",
    )
    # date_hierarchy = "opened_at"
    ordering = ("-opened_at", "-id")
    list_select_related = ("branch", "employee_open", "employee_close")
    list_per_page = 30
    save_on_top = True

    readonly_fields = (
        "opened_at",
        "closed_at",
        "created_at",
        "total_billed",
        "total_collected",
        "expected_cash",
        "difference",
        "paid_count",
        "pending_count",
        "grace_count",
        "open_count",
        "folio_end",
    )

    fieldsets = (
        (
            "Turno y sucursal",
            {
                "fields": (
                    "branch",
                    ("shift_name", "shift_label"),
                    "status",
                    ("employee_open", "employee_close"),
                    ("opened_at", "closed_at"),
                )
            },
        ),
        (
            "Consecutivo corto (1..999)",
            {
                "fields": (
                    ("folio_start", "folio_end"),
                    "reset_folio_on_next_shift",
                )
            },
        ),
        (
            "Cuadre de caja",
            {
                "fields": (
                    ("opening_balance", "declared_cash"),
                    ("total_billed", "total_collected"),
                    ("expected_cash", "difference"),
                )
            },
        ),
        (
            "Contadores de sesiones",
            {
                "fields": (
                    ("paid_count", "pending_count", "grace_count", "open_count"),
                )
            },
        ),
        (
            "Notas y auditoría",
            {
                "fields": ("notes", "created_at"),
            },
        ),
    )

    actions = (
        "refresh_open_closure_metrics",
        "mark_reset_folio_true",
        "mark_reset_folio_false",
    )

    def get_readonly_fields(self, request, obj=None):
        ro = list(super().get_readonly_fields(request, obj))
        if obj and obj.status == CashClosureStatus.CLOSED:
            # Proteger cierres ya liquidados contra ediciones accidentales
            ro.extend(
                [
                    "branch",
                    "shift_name",
                    "shift_label",
                    "status",
                    "employee_open",
                    "employee_close",
                    "opening_balance",
                    "declared_cash",
                    "folio_start",
                ]
            )
        return tuple(dict.fromkeys(ro))

    @admin.display(description="Turno", ordering="shift_name")
    def shift_badge(self, obj: CashClosure):
        label = obj.shift_label or obj.get_shift_name_display()
        colors = {
            ShiftName.MORNING: ("#fef3c7", "#92400e"),
            ShiftName.AFTERNOON: ("#dbeafe", "#1e40af"),
            ShiftName.NIGHT: ("#ede9fe", "#5b21b6"),
            ShiftName.CUSTOM: ("#f3f4f6", "#374151"),
        }
        bg, fg = colors.get(obj.shift_name, ("#f3f4f6", "#374151"))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;border-radius:999px;font-weight:600;font-size:11px;">{}</span>',
            bg,
            fg,
            label,
        )

    @admin.display(description="Estado", ordering="status")
    def status_badge(self, obj: CashClosure):
        if obj.status == CashClosureStatus.OPEN:
            return format_html(
                '<span style="background:#dcfce7;color:#166534;padding:2px 8px;border-radius:999px;font-weight:600;font-size:11px;">Abierto</span>'
            )
        return format_html(
            '<span style="background:#e5e7eb;color:#1f2937;padding:2px 8px;border-radius:999px;font-weight:600;font-size:11px;">Cerrado</span>'
        )

    @admin.display(description="Folios", ordering="folio_start")
    def folio_range_display(self, obj: CashClosure):
        end_val = obj.folio_end
        if end_val is None:
            max_folio = (
                obj.parking_sessions.exclude(shift_folio__isnull=True)
                .aggregate(m=Max("shift_folio"))
                .get("m")
            )
            end_txt = str(max_folio) if max_folio is not None else "…"
        else:
            end_txt = str(end_val)
        return f"{obj.folio_start} → {end_txt}"

    @admin.display(description="Base", ordering="opening_balance")
    def opening_balance_fmt(self, obj: CashClosure):
        return _fmt_money(obj.opening_balance)

    @admin.display(description="Recaudado", ordering="total_collected")
    def total_collected_fmt(self, obj: CashClosure):
        return _fmt_money(obj.total_collected)

    @admin.display(description="Esperado", ordering="expected_cash")
    def expected_cash_fmt(self, obj: CashClosure):
        return _fmt_money(obj.expected_cash)

    @admin.display(description="Declarado", ordering="declared_cash")
    def declared_cash_fmt(self, obj: CashClosure):
        if obj.declared_cash is None:
            return "—"
        return _fmt_money(obj.declared_cash)

    @admin.display(description="Diferencia", ordering="difference")
    def difference_badge(self, obj: CashClosure):
        if obj.status == CashClosureStatus.OPEN or obj.declared_cash is None:
            return "—"
        diff = Decimal(str(obj.difference or "0.00"))
        if diff == Decimal("0.00"):
            return format_html('<span style="color:#15803d;font-weight:600;">$0.00</span>')
        if diff > Decimal("0.00"):
            return format_html(
                '<span style="color:#1d4ed8;font-weight:600;">+{}</span>',
                _fmt_money(diff),
            )
        return format_html(
            '<span style="color:#b91c1c;font-weight:600;">{}</span>',
            _fmt_money(diff),
        )

    @admin.display(description="Tickets (P/Pen/G/A)")
    def tickets_summary(self, obj: CashClosure):
        return (
            f"{obj.paid_count} / {obj.pending_count} / "
            f"{obj.grace_count} / {obj.open_count}"
        )

    @admin.action(description="Recalcular vista previa de turnos abiertos")
    def refresh_open_closure_metrics(self, request, queryset):
        updated = 0
        skipped = 0
        now = timezone.now()
        for closure in queryset.select_related("branch"):
            if closure.status != CashClosureStatus.OPEN:
                skipped += 1
                continue
            metrics = CashClosure.compute_preview(closure.branch, closure.opened_at, now)
            max_folio = (
                closure.parking_sessions.exclude(shift_folio__isnull=True)
                .aggregate(m=Max("shift_folio"))
                .get("m")
            )
            closure.total_billed = metrics["total_billed"]
            closure.total_collected = metrics["total_collected"]
            closure.expected_cash = closure.opening_balance + metrics["total_collected"]
            closure.paid_count = metrics["paid_count"]
            closure.pending_count = metrics["pending_count"]
            closure.grace_count = metrics["grace_count"]
            closure.open_count = metrics["open_count"]
            if max_folio is not None:
                closure.folio_end = max_folio
            closure.save(
                update_fields=[
                    "total_billed",
                    "total_collected",
                    "expected_cash",
                    "paid_count",
                    "pending_count",
                    "grace_count",
                    "open_count",
                    "folio_end",
                ]
            )
            updated += 1
        if updated:
            self.message_user(
                request,
                f"Métricas actualizadas en {updated} cierre(s) abierto(s).",
                level=messages.SUCCESS,
            )
        if skipped:
            self.message_user(
                request,
                f"Se omitieron {skipped} cierre(s) ya cerrados.",
                level=messages.WARNING,
            )

    @admin.action(description="Reiniciar consecutivo en el próximo turno (reset=True)")
    def mark_reset_folio_true(self, request, queryset):
        count = queryset.update(reset_folio_on_next_shift=True)
        self.message_user(
            request,
            f"Marcado reset_folio_on_next_shift=True en {count} registro(s).",
            level=messages.SUCCESS,
        )

    @admin.action(description="Continuar consecutivo en el próximo turno (reset=False)")
    def mark_reset_folio_false(self, request, queryset):
        count = queryset.update(reset_folio_on_next_shift=False)
        self.message_user(
            request,
            f"Marcado reset_folio_on_next_shift=False en {count} registro(s).",
            level=messages.SUCCESS,
        )