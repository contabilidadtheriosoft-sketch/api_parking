from django.forms.models import model_to_dict
from django.db import models


class VehicleType(models.TextChoices):
    CAR = "car", "Carro / Automóvil"
    MOTORCYCLE = "motorcycle", "Moto"
    SUV = "suv", "Camioneta"
    BICYCLE = "bicycle", "Bicicleta"
    CART = "cart", "Carrito / Carretilla / Ambulante"
    TRICYCLE = "tricycle", "Triciclo / Bicitaxi / Zorra"
    TRUCK = "truck", "Camión / Turbo"
    OTHER = "other", "Otro (perol, caja, etc.)"

    @classmethod
    def get_all_vehicle_type(cls):
        return [
            {"value": value, "label": str(label)}
            for value, label in cls.choices
        ]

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