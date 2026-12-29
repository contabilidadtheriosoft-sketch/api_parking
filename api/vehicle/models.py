from django.db import models


class VehicleType(models.TextChoices):
    CAR = "car", "Automóvil"
    MOTORCYCLE = "motorcycle", "Motocicleta"
    HEAVY = "heavy", "Pesado"
    BICYCLE = "bicycle", "Bicicleta"
    EV = "ev", "Eléctrico"


class Vehicle(models.Model):
    branch = models.ForeignKey(
        "branch.Branch",
        on_delete=models.CASCADE,
        related_name="vehicles",
    )
    plate = models.CharField(max_length=15, db_index=True)
    vehicle_type = models.CharField(
        max_length=20,
        choices=VehicleType.choices,
        default=VehicleType.CAR,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "vehicle"
        constraints = [
            models.UniqueConstraint(
                fields=["branch", "plate"],
                name="uq_vehicle_branch_plate",
            )
        ]

    def __str__(self):
        return f"{self.plate} ({self.get_vehicle_type_display()})"