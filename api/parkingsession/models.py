import math
import uuid
from decimal import Decimal, ROUND_HALF_UP

from django.db import models, transaction
from django.utils import timezone

from vehicle.models import VehicleType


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

    session_type = models.CharField(
        max_length=20,
        choices=ParkingSessionType.choices,
        default=ParkingSessionType.TEMPORARY,
        db_index=True,
    )
    ticket_code = models.CharField(max_length=36, unique=True, editable=False)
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
        ]
        ordering = ["-entry_at"]

    def __str__(self):
        return f"{self.ticket_code} - {self.plate} ({self.get_status_display()})"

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
    def duration_minutes(self) -> int:
        end = self.exit_at or timezone.now()
        delta = end - self.entry_at
        return max(int(delta.total_seconds() // 60), 0)

    # =========================================================
    # ENTRADA TEMPORAL (CHECK-IN)
    # =========================================================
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

            session = cls.objects.create(
                branch=locked_branch,
                vehicle=None,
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

    # =========================================================
    # SALIDA TEMPORAL (CHECK-OUT)
    # =========================================================
    @classmethod
    def check_out_temporary(
        cls,
        ticket_code=None,
        branch=None,
        plate=None,
        employee=None,
        grace_minutes=15,
        rate_per_hour=Decimal("3000.00"),
        amount_paid=None,
    ):
        with transaction.atomic():
            qs = cls.objects.select_for_update().filter(
                session_type=ParkingSessionType.TEMPORARY,
                status=ParkingSessionStatus.OPEN,
            )

            if ticket_code:
                session = qs.filter(ticket_code=ticket_code).first()
            elif branch and plate:
                clean_plate = cls.normalize_plate(plate)
                session = (
                    qs.filter(branch=branch, plate=clean_plate)
                    .order_by("-entry_at")
                    .first()
                )
            else:
                return {
                    "result": False,
                    "message": "Debe enviar ticket_code o (branch y plate).",
                    "session": None,
                }

            if not session:
                return {
                    "result": False,
                    "message": "No se encontró un ticket temporal abierto.",
                    "session": None,
                }

            session.exit_at = timezone.now()
            session.employee_exit = employee
            minutes = session.duration_minutes

            if minutes <= grace_minutes:
                session.amount_due = Decimal("0.00")
                session.amount_paid = Decimal("0.00")
                session.status = ParkingSessionStatus.GRACE_EXIT
            else:
                hours = math.ceil(minutes / 60)
                due = cls._quantize_money(Decimal(hours) * Decimal(str(rate_per_hour)))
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
            "minutes": minutes,
            "amount_due": session.amount_due,
            "amount_paid": session.amount_paid,
        }