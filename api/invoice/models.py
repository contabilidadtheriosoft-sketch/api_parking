from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from branch.models import Branch
from customer.models import Customer 
from employee.models import Employee
from setting.models import Paymenth_Form, Paymenth_Method


class Invoice(models.Model):
    prefix = models.CharField(max_length=10, null=True, blank=True)
    number = models.PositiveIntegerField(default=1)
    type_document = models.IntegerField(db_index=True)
    date = models.DateTimeField(default=timezone.now)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="invoices")
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="invoices")
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=120, default="issued")
    notes = models.CharField(max_length=120, null=True, blank=True)
    anulled = models.BooleanField(default=False)
    credit_note_applied = models.BooleanField(default=False)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True)

    # DIAN / FE
    urlinvoicexml = models.CharField(max_length=250, null=True, blank=True)
    urlinvoicepdf = models.CharField(max_length=250, null=True, blank=True)
    attacheddocument = models.CharField(max_length=250, null=True, blank=True)
    QRStr = models.CharField(max_length=500, null=True, blank=True)
    cude = models.CharField(max_length=255, null=True, blank=True)
    cufe = models.CharField(max_length=255, null=True, blank=True)

    # Nota crédito
    urlinvoicexml_nc = models.CharField(max_length=250, null=True, blank=True)
    urlinvoicepdf_nc = models.CharField(max_length=250, null=True, blank=True)
    attacheddocument_nc = models.CharField(max_length=250, null=True, blank=True)
    QRStr_nc = models.CharField(max_length=500, null=True, blank=True)

    import_received = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    withholding_tax = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["branch", "type_document", "prefix", "number"],
                name="unique_invoice_number_per_branch_type_prefix",
            )
        ]

    def __str__(self):
        return f"{self.prefix or ''}{self.number} (tipo {self.type_document})"


class Details(models.Model):
    code = models.CharField(max_length=10, null=True, blank=True)
    description = models.CharField(max_length=150)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("1.00"))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tax = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))],
    )
    discount = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))],
    )
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="details")


class PaymentForm(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="payment_forms")
    payment_form = models.ForeignKey(Paymenth_Form, on_delete=models.CASCADE)
    payment_method = models.ForeignKey(Paymenth_Method, on_delete=models.CASCADE)
    payment_due_date = models.DateTimeField()
    duration_measure = models.IntegerField()