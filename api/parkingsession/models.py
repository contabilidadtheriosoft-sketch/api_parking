import math
import uuid
from decimal import Decimal, ROUND_HALF_UP

from django.db import models, transaction
from django.utils import timezone

from vehicle.models import VehicleType


class BillingMode(models.TextChoices):
    HOURLY = "hourly", "Por hora"
    FRACTION = "fraction", "Por fracción de hora"
    FIXED_DAY = "fixed_day", "Tarifa fija / día / pernocta"


class ParkingRate(models.Model):
    branch = models.ForeignKey(
        "branch.Branch",
        on_delete=models.CASCADE,
        related_name="parking_rates",
    )
    vehicle_type = models.CharField(
        max_length=20,
        choices=VehicleType.choices,
        default=VehicleType.CAR,
    )
    name = models.CharField(
        max_length=80,
        blank=True,
        help_text="Ej: Carrito empanadas, Moto estándar, Camioneta doble cabina",
    )
    billing_mode = models.CharField(
        max_length=20,
        choices=BillingMode.choices,
        default=BillingMode.HOURLY,
    )
    rate_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Valor por hora, por fracción o tarifa fija según billing_mode.",
    )
    fraction_minutes = models.PositiveIntegerField(
        default=15,
        help_text="Solo aplica si billing_mode es 'fraction' (ej: 15 o 30 min).",
    )
    grace_minutes = models.PositiveIntegerField(
        default=10,
        help_text="Minutos de tolerancia sin cobro.",
    )
    round_to = models.PositiveIntegerField(
        default=0,
        help_text="Redondeo comercial en pesos (ej: 100 o 50). 0 = sin redondeo.",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "parking_rate"
        constraints = [
            models.UniqueConstraint(
                fields=["branch", "vehicle_type"],
                name="unique_rate_per_branch_vehicle_type",
            )
        ]

    def __str__(self):
        label = self.name or self.get_vehicle_type_display()
        return (
            f"{self.branch_id} - {label}: ${self.rate_amount} "
            f"({self.get_billing_mode_display()})"
        )

    @staticmethod
    def _quantize_money(amount: Decimal) -> Decimal:
        return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _round_commercial(self, amount: Decimal) -> Decimal:
        amount = self._quantize_money(amount)
        if amount <= Decimal("0.00") or not self.round_to:
            return amount
        step = Decimal(self.round_to)
        units = (amount / step).to_integral_value(rounding=ROUND_HALF_UP)
        return self._quantize_money(units * step)

    def calculate_amount_from_seconds(self, seconds: int) -> Decimal:
        """Calcula el valor a cobrar según segundos reales y modo de cobro."""
        grace_seconds = max(self.grace_minutes, 0) * 60
        if seconds <= grace_seconds:
            return Decimal("0.00")

        if self.billing_mode == BillingMode.FIXED_DAY:
            return self._round_commercial(self.rate_amount)

        if self.billing_mode == BillingMode.FRACTION:
            step_seconds = max(self.fraction_minutes, 1) * 60
            units = math.ceil(seconds / step_seconds)
            return self._round_commercial(Decimal(units) * self.rate_amount)

        rate_per_second = self.rate_amount / Decimal("3600")
        return self._round_commercial(Decimal(seconds) * rate_per_second)

    @classmethod
    def get_active_rate(cls, branch, vehicle_type: str):
        return cls.objects.filter(
            branch=branch,
            vehicle_type=vehicle_type,
            is_active=True,
        ).first()


class ParkingSessionStatus(models.TextChoices):
    OPEN = "open", "Abierto"
    GRACE_EXIT = "grace_exit", "Salida en periodo de gracia"
    PENDING_PAYMENT = "pending_payment", "Pendiente de pago"
    PAID = "paid", "Pagado"
    CANCELLED = "cancelled", "Anulado"


class ParkingSessionType(models.TextChoices):
    TEMPORARY = "temporary", "Temporal"
    MONTHLY = "monthly", "Mensualidad"
    COURTESY = "courtesy", "Cortesía"


class ParkingSession(models.Model):
    branch = models.ForeignKey(
        "branch.Branch",
        on_delete=models.CASCADE,
        related_name="parking_sessions",
    )
    vehicle = models.ForeignKey(
        "vehicle.Vehicle",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sessions",
    )
    cash_closure = models.ForeignKey(
        "cashclosure.CashClosure",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="parking_sessions",
    )

    session_type = models.CharField(
        max_length=20,
        choices=ParkingSessionType.choices,
        default=ParkingSessionType.TEMPORARY,
        db_index=True,
    )
    ticket_code = models.CharField(max_length=36, unique=True, editable=False)
    shift_folio = models.PositiveIntegerField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Consecutivo corto visible en el turno (ej: 1..999 -> 001..999).",
    )
    plate = models.CharField(max_length=15, db_index=True)
    vehicle_type = models.CharField(
        max_length=20,
        choices=VehicleType.choices,
        default=VehicleType.CAR,
    )

    entry_at = models.DateTimeField(default=timezone.now, db_index=True)
    exit_at = models.DateTimeField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=ParkingSessionStatus.choices,
        default=ParkingSessionStatus.OPEN,
        db_index=True,
    )

    employee_entry = models.ForeignKey(
        "employee.Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sessions_entered",
    )
    employee_exit = models.ForeignKey(
        "employee.Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sessions_exited",
    )

    amount_due = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    amount_paid = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    notes = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "parking_session"
        indexes = [
            models.Index(fields=["branch", "plate", "status"]),
            models.Index(fields=["branch", "session_type", "status"]),
            models.Index(fields=["branch", "entry_at"]),
            models.Index(fields=["branch", "cash_closure", "shift_folio"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["branch", "cash_closure", "shift_folio"],
                condition=models.Q(
                    cash_closure__isnull=False, shift_folio__isnull=False
                ),
                name="unique_shift_folio_per_closure",
            )
        ]
        ordering = ["-entry_at"]

    def __str__(self):
        folio = self.shift_folio_display or self.ticket_code
        return f"{folio} ({self.ticket_code}) - {self.plate} ({self.get_status_display()})"

    @property
    def shift_folio_display(self):
        if self.shift_folio is None:
            return None
        return str(self.shift_folio)

    @staticmethod
    def normalize_plate(plate: str) -> str:
        return (plate or "").strip().upper().replace(" ", "")

    @staticmethod
    def _quantize_money(amount: Decimal) -> Decimal:
        return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def save(self, *args, **kwargs):
        if self.plate:
            self.plate = self.normalize_plate(self.plate)
        if not self.ticket_code:
            self.ticket_code = f"TK-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    @property
    def duration_seconds(self) -> int:
        end = self.exit_at or timezone.now()
        delta = end - self.entry_at
        return max(int(delta.total_seconds()), 0)

    @property
    def duration_minutes(self) -> int:
        return self.duration_seconds // 60

    @classmethod
    def _next_shift_folio(cls, branch, cash_closure) -> int | None:
        if cash_closure is None:
            return None
        last_folio = (
            cls.objects.filter(branch=branch, cash_closure=cash_closure)
            .exclude(shift_folio__isnull=True)
            .aggregate(max_folio=models.Max("shift_folio"))
            .get("max_folio")
        )
        next_num = (last_folio or 0) + 1
        return next_num

    @classmethod
    def check_in_temporary(
        cls,
        branch,
        plate,
        vehicle_type=VehicleType.CAR,
        employee=None,
        notes=None,
    ):
        from branch.models import Branch
        from cashclosure.models import CashClosure, CashClosureStatus

        clean_plate = cls.normalize_plate(plate)
        if not clean_plate:
            return {
                "result": False,
                "message": "La placa es obligatoria.",
                "session": None,
            }

        with transaction.atomic():
            locked_branch = Branch.objects.select_for_update().get(pk=branch.pk)

            already_open = (
                cls.objects.select_for_update()
                .filter(
                    branch=locked_branch,
                    plate=clean_plate,
                    session_type=ParkingSessionType.TEMPORARY,
                    status=ParkingSessionStatus.OPEN,
                )
                .exists()
            )
            if already_open:
                return {
                    "result": False,
                    "message": (
                        f"El vehículo temporal con placa {clean_plate} "
                        "ya tiene un ingreso abierto."
                    ),
                    "session": None,
                }

            occupied = cls.objects.filter(
                branch=locked_branch,
                status=ParkingSessionStatus.OPEN,
            ).count()

            if locked_branch.total_spots <= 0 or occupied >= locked_branch.total_spots:
                return {
                    "result": False,
                    "message": "No hay puestos disponibles en esta sucursal.",
                    "session": None,
                }

            open_closure = (
                CashClosure.objects.select_for_update()
                .filter(branch=locked_branch, status=CashClosureStatus.OPEN)
                .first()
            )
            next_folio = cls._next_shift_folio(locked_branch, open_closure)

            session = cls.objects.create(
                branch=locked_branch,
                vehicle=None,
                cash_closure=open_closure,
                shift_folio=next_folio,
                session_type=ParkingSessionType.TEMPORARY,
                plate=clean_plate,
                vehicle_type=vehicle_type,
                employee_entry=employee,
                notes=notes,
                entry_at=timezone.now(),
                status=ParkingSessionStatus.OPEN,
            )

        return {
            "result": True,
            "message": "Ingreso temporal registrado correctamente",
            "session": session,
        }

    @classmethod
    def check_out_temporary(
        cls,
        ticket_code=None,
        shift_folio=None,
        branch_id=None,
        employee=None,
        amount_paid=None,
        fallback_grace_minutes=10,
        fallback_rate_per_hour=Decimal("3000.00"),
    ):
        from cashclosure.models import CashClosure, CashClosureStatus

        clean_ticket = (ticket_code or "").strip().upper()
        raw_folio = shift_folio

        if raw_folio is None and clean_ticket and not clean_ticket.startswith("TK-"):
            digits = clean_ticket.lstrip("0")
            if clean_ticket.isdigit() or (digits and digits.isdigit()):
                raw_folio = clean_ticket
                clean_ticket = ""

        if not clean_ticket and raw_folio in (None, ""):
            return {
                "result": False,
                "message": "Debe enviar shift_folio o ticket_code.",
                "session": None,
            }

        folio_num = None
        if raw_folio not in (None, ""):
            try:
                folio_num = int(str(raw_folio).strip())
                if folio_num <= 0:
                    raise ValueError()
            except (ValueError, TypeError):
                return {
                    "result": False,
                    "message": "shift_folio inválido (use 1..999 o 001..999).",
                    "session": None,
                }

        with transaction.atomic():
            base_qs = cls.objects.select_for_update().filter(
                session_type=ParkingSessionType.TEMPORARY,
                status=ParkingSessionStatus.OPEN,
            )

            if clean_ticket:
                session = base_qs.filter(ticket_code=clean_ticket).first()
            else:
                folio_qs = base_qs.filter(shift_folio=folio_num)
                if branch_id is not None:
                    folio_qs = folio_qs.filter(branch_id=branch_id)
                    open_closure = CashClosure.objects.filter(
                        branch_id=branch_id,
                        status=CashClosureStatus.OPEN,
                    ).first()
                    if open_closure:
                        open_folio_qs = folio_qs.filter(cash_closure=open_closure)
                        if open_folio_qs.exists():
                            folio_qs = open_folio_qs

                matches = list(folio_qs.order_by("-entry_at")[:2])
                if len(matches) > 1:
                    return {
                        "result": False,
                        "message": (
                            f"El folio {folio_num:03d} coincide con más de un ticket abierto; "
                            "envíe ticket_code o branch_id."
                        ),
                        "session": None,
                    }
                session = matches[0] if matches else None

            if not session:
                return {
                    "result": False,
                    "message": "No se encontró un ticket temporal abierto.",
                    "session": None,
                }

            session.exit_at = timezone.now()
            session.employee_exit = employee

            seconds = session.duration_seconds
            minutes = seconds // 60

            rate_obj = ParkingRate.get_active_rate(
                session.branch, session.vehicle_type
            )

            if rate_obj:
                grace_seconds = max(rate_obj.grace_minutes, 0) * 60
                due = rate_obj.calculate_amount_from_seconds(seconds)
            else:
                grace_seconds = max(fallback_grace_minutes, 0) * 60
                if seconds <= grace_seconds:
                    due = Decimal("0.00")
                else:
                    rate_per_second = Decimal(str(fallback_rate_per_hour)) / Decimal(
                        "3600"
                    )
                    due = cls._quantize_money(Decimal(seconds) * rate_per_second)

            if seconds <= grace_seconds:
                session.amount_due = Decimal("0.00")
                session.amount_paid = Decimal("0.00")
                session.status = ParkingSessionStatus.GRACE_EXIT
            else:
                paid = (
                    Decimal("0.00")
                    if amount_paid is None
                    else cls._quantize_money(Decimal(str(amount_paid)))
                )
                session.amount_due = due
                session.amount_paid = paid
                session.status = (
                    ParkingSessionStatus.PAID
                    if paid >= due
                    else ParkingSessionStatus.PENDING_PAYMENT
                )

            session.save(
                update_fields=[
                    "exit_at",
                    "employee_exit",
                    "amount_due",
                    "amount_paid",
                    "status",
                    "updated_at",
                ]
            )

        return {
            "result": True,
            "message": "Salida temporal registrada correctamente",
            "session": session,
            "seconds": seconds,
            "minutes": minutes,
            "amount_due": session.amount_due,
            "amount_paid": session.amount_paid,
        }

    @classmethod
    def pay_session(
        cls,
        ticket_code=None,
        shift_folio=None,
        branch_id=None,
        amount_paid=None,
        employee=None,
    ):
        from cashclosure.models import CashClosure, CashClosureStatus

        clean_ticket = (ticket_code or "").strip().upper()
        raw_folio = shift_folio

        if raw_folio is None and clean_ticket and not clean_ticket.startswith("TK-"):
            if clean_ticket.isdigit():
                raw_folio = clean_ticket
                clean_ticket = ""

        if not clean_ticket and raw_folio in (None, ""):
            return {
                "result": False,
                "message": "Debe enviar shift_folio o ticket_code.",
                "session": None,
            }

        folio_num = None
        if raw_folio not in (None, ""):
            try:
                folio_num = int(str(raw_folio).strip())
                if folio_num <= 0:
                    raise ValueError()
            except (ValueError, TypeError):
                return {
                    "result": False,
                    "message": "shift_folio inválido (use 1..999).",
                    "session": None,
                }

        try:
            paid = cls._quantize_money(Decimal(str(amount_paid)))
        except Exception:
            return {
                "result": False,
                "message": "El valor de amount_paid no es válido.",
                "session": None,
            }

        if paid <= Decimal("0.00"):
            return {
                "result": False,
                "message": "El monto pagado debe ser mayor a 0.",
                "session": None,
            }

        with transaction.atomic():
            if clean_ticket:
                session = (
                    cls.objects.select_for_update()
                    .filter(ticket_code=clean_ticket)
                    .first()
                )
            else:
                base_qs = cls.objects.select_for_update().filter(shift_folio=folio_num)
                if branch_id is not None:
                    base_qs = base_qs.filter(branch_id=branch_id)

                open_closure = None
                if branch_id is not None:
                    open_closure = CashClosure.objects.filter(
                        branch_id=branch_id,
                        status=CashClosureStatus.OPEN,
                    ).first()

                session = None

                # 1) Turno abierto + pendiente de pago (camino feliz)
                if open_closure:
                    matches = list(
                        base_qs.filter(
                            cash_closure=open_closure,
                            status=ParkingSessionStatus.PENDING_PAYMENT,
                        ).order_by("-entry_at")[:2]
                    )
                    if len(matches) == 1:
                        session = matches[0]
                    elif len(matches) > 1:
                        return {
                            "result": False,
                            "message": (
                                f"El folio {folio_num} tiene {len(matches)} tickets pendientes "
                                "en el turno actual; envíe ticket_code."
                            ),
                            "session": None,
                        }

                # 2) Si no hubo match único en turno abierto, buscar pendientes en la sede/filtro
                if session is None:
                    pending_matches = list(
                        base_qs.filter(
                            status=ParkingSessionStatus.PENDING_PAYMENT
                        ).order_by("-entry_at")[:2]
                    )
                    if len(pending_matches) == 1:
                        session = pending_matches[0]
                    elif len(pending_matches) > 1:
                        return {
                            "result": False,
                            "message": (
                                f"El folio {folio_num} coincide con más de un ticket pendiente; "
                                "envíe ticket_code o branch_id."
                            ),
                            "session": None,
                        }

                # 3) Fallback (ej. ticket ya pagado o en gracia para devolver estado claro)
                if session is None:
                    fallback_qs = base_qs
                    if open_closure and base_qs.filter(cash_closure=open_closure).exists():
                        fallback_qs = base_qs.filter(cash_closure=open_closure)
                    fb_matches = list(fallback_qs.order_by("-entry_at")[:2])
                    if len(fb_matches) > 1:
                        return {
                            "result": False,
                            "message": (
                                f"El folio {folio_num} coincide con más de un ticket; "
                                "envíe ticket_code o branch_id."
                            ),
                            "session": None,
                        }
                    session = fb_matches[0] if fb_matches else None

            if not session:
                return {
                    "result": False,
                    "message": "No se encontró el ticket.",
                    "session": None,
                }

            if session.status != ParkingSessionStatus.PENDING_PAYMENT:
                return {
                    "result": False,
                    "message": (
                        f"El ticket no está pendiente de pago "
                        f"(estado actual: {session.get_status_display()})."
                    ),
                    "session": session,
                }

            total_paid = cls._quantize_money(session.amount_paid + paid)
            session.amount_paid = total_paid
            if employee is not None:
                session.employee_exit = employee

            if total_paid >= session.amount_due:
                session.status = ParkingSessionStatus.PAID
                change = cls._quantize_money(total_paid - session.amount_due)
                pending = Decimal("0.00")
            else:
                change = Decimal("0.00")
                pending = cls._quantize_money(session.amount_due - total_paid)

            session.save(
                update_fields=[
                    "amount_paid",
                    "employee_exit",
                    "status",
                    "updated_at",
                ]
            )

        return {
            "result": True,
            "message": (
                "Pago registrado y ticket liquidado."
                if session.status == ParkingSessionStatus.PAID
                else "Abono registrado, aún queda saldo pendiente."
            ),
            "session": session,
            "amount_due": session.amount_due,
            "amount_paid": session.amount_paid,
            "pending_amount": pending,
            "change": change,
        }