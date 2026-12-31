from decimal import Decimal, ROUND_HALF_UP
from django.db import models, transaction
from django.utils import timezone

from parkingsession.models import ParkingSession, ParkingSessionStatus


def q_money(val) -> Decimal:
    return Decimal(str(val or "0.00")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class CashClosureStatus(models.TextChoices):
    OPEN = "open", "Abierto"
    CLOSED = "closed", "Cerrado"

class ShiftName(models.TextChoices):
    MORNING = "morning", "Mañana"
    AFTERNOON = "afternoon", "Tarde"
    NIGHT = "night", "Noche"
    CUSTOM = "custom", "Personalizado"

class CashClosure(models.Model):
    branch = models.ForeignKey(
        "branch.Branch",
        on_delete=models.CASCADE,
        related_name="cash_closures",
    )
    employee_open = models.ForeignKey(
        "employee.Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="closures_opened",
    )
    employee_close = models.ForeignKey(
        "employee.Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="closures_closed",
    )

    shift_name = models.CharField(
        max_length=16,
        choices=ShiftName.choices,
        default=ShiftName.CUSTOM,
        db_index=True,
    )
    shift_label = models.CharField(
        max_length=40,
        blank=True,
        help_text="Ej: Turno mañana, Nocturno festivo, Caja 1",
    )

    status = models.CharField(
        max_length=16,
        choices=CashClosureStatus.choices,
        default=CashClosureStatus.OPEN,
        db_index=True,
    )

    opened_at = models.DateTimeField(default=timezone.now, db_index=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    # Control del consecutivo corto (1..999) amarrado al turno
    folio_start = models.PositiveIntegerField(default=1)
    folio_end = models.PositiveIntegerField(null=True, blank=True)
    reset_folio_on_next_shift = models.BooleanField(default=False)

    opening_balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_billed = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_collected = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    expected_cash = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    declared_cash = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    difference = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    paid_count = models.PositiveIntegerField(default=0)
    pending_count = models.PositiveIntegerField(default=0)
    grace_count = models.PositiveIntegerField(default=0)
    open_count = models.PositiveIntegerField(default=0)

    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cash_closure"
        indexes = [
            models.Index(fields=["branch", "status", "opened_at"]),
            models.Index(fields=["branch", "shift_name", "opened_at"]),
        ]
        ordering = ["-opened_at"]

    @classmethod
    def compute_preview(cls, branch, since_dt, until_dt=None):
        until_dt = until_dt or timezone.now()
        base_qs = ParkingSession.objects.filter(
            branch=branch,
            exit_at__isnull=False,
            exit_at__gt=since_dt,
            exit_at__lte=until_dt,
        )

        paid_qs = base_qs.filter(status=ParkingSessionStatus.PAID)
        pending_qs = base_qs.filter(status=ParkingSessionStatus.PENDING_PAYMENT)
        grace_qs = base_qs.filter(status=ParkingSessionStatus.GRACE_EXIT)
        open_count = ParkingSession.objects.filter(
            branch=branch,
            status=ParkingSessionStatus.OPEN,
        ).count()

        total_billed = q_money(sum((s.amount_due for s in paid_qs), Decimal("0.00")))
        # Ojo: si en tu flujo pay_session guarda el monto recibido (ej. 20000 sobre 1550),
        # para el cuadre contable usa amount_due en tickets PAID (o resta cambio si guardas pagos).
        total_collected = total_billed

        return {
            "since_at": since_dt.isoformat(),
            "until_at": until_dt.isoformat(),
            "paid_count": paid_qs.count(),
            "pending_count": pending_qs.count(),
            "grace_count": grace_qs.count(),
            "open_count": open_count,
            "total_billed": total_billed,
            "total_collected": total_collected,
        }

    @classmethod
    def open_shift(
        cls,
        branch,
        opening_balance=Decimal("0.00"),
        employee=None,
        notes=None,
        reset_folio=False,
        shift_name=ShiftName.CUSTOM,
        shift_label="",
    ):
        with transaction.atomic():
            existing = (
                cls.objects.select_for_update()
                .filter(branch=branch, status=CashClosureStatus.OPEN)
                .first()
            )
            if existing:
                return False, "Ya existe un turno de caja abierto para esta sucursal.", existing

            last_closure = (
                cls.objects.filter(branch=branch, status=CashClosureStatus.CLOSED)
                .order_by("-closed_at", "-id")
                .first()
            )

            should_reset = bool(reset_folio) or bool(
                last_closure and last_closure.reset_folio_on_next_shift
            )

            if should_reset or not last_closure:
                folio_start = 1
            else:
                last_folio = (
                    last_closure.parking_sessions.exclude(shift_folio__isnull=True)
                    .aggregate(max_folio=models.Max("shift_folio"))
                    .get("max_folio")
                )
                base_folio = last_folio if last_folio is not None else last_closure.folio_end
                folio_start = (base_folio or 0) + 1
                if folio_start > 999:
                    folio_start = 1

            valid_shifts = {choice for choice, _ in ShiftName.choices}
            clean_shift_name = shift_name if shift_name in valid_shifts else ShiftName.CUSTOM
            clean_shift_label = (shift_label or "").strip()[:40]

            closure = cls.objects.create(
                branch=branch,
                employee_open=employee,
                shift_name=clean_shift_name,
                shift_label=clean_shift_label,
                opening_balance=q_money(opening_balance),
                folio_start=folio_start,
                notes=notes,
            )
            return True, "Turno de caja abierto correctamente.", closure

    @classmethod
    def close_shift(
        cls,
        branch,
        declared_cash,
        employee=None,
        notes=None,
        reset_folio_on_next_shift=None,
    ):
        with transaction.atomic():
            closure = (
                cls.objects.select_for_update()
                .filter(branch=branch, status=CashClosureStatus.OPEN)
                .first()
            )
            if not closure:
                return False, "No hay un turno de caja abierto para cerrar.", None

            now = timezone.now()
            metrics = cls.compute_preview(branch, closure.opened_at, now)
            declared = q_money(declared_cash)
            expected_cash = q_money(closure.opening_balance + metrics["total_collected"])
            diff = q_money(declared - expected_cash)

            last_folio = (
                closure.parking_sessions.exclude(shift_folio__isnull=True)
                .aggregate(max_folio=models.Max("shift_folio"))
                .get("max_folio")
            )

            closure.status = CashClosureStatus.CLOSED
            closure.closed_at = now
            closure.employee_close = employee
            closure.folio_end = last_folio
            if reset_folio_on_next_shift is not None:
                closure.reset_folio_on_next_shift = bool(reset_folio_on_next_shift)
            closure.total_billed = metrics["total_billed"]
            closure.total_collected = metrics["total_collected"]
            closure.expected_cash = expected_cash
            closure.declared_cash = declared
            closure.difference = diff
            closure.paid_count = metrics["paid_count"]
            closure.pending_count = metrics["pending_count"]
            closure.grace_count = metrics["grace_count"]
            closure.open_count = metrics["open_count"]
            if notes:
                closure.notes = f"{closure.notes}\n{notes}".strip() if closure.notes else notes

            closure.save()
            return True, "Cierre de caja registrado correctamente.", closure