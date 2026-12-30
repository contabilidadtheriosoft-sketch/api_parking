from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.core.exceptions import ObjectDoesNotExist
from django.forms.models import model_to_dict
from company.models import Company
from django.db.models import Q
from django.db import models

class Supplier(models.Model):
    nit = models.BigIntegerField()
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    create_date = models.DateTimeField(auto_now_add=True)
    company = models.ForeignKey(Company, on_delete=models.CASCADE)

    def __str__(self):
        return f"Suppier: {self.name.title()} - Company: {self.company.business_name.title()}"

    @classmethod
    def create_or_update_supplier(cls, data):
        result = False
        message = None
        try:
            supplier, created = cls.objects.update_or_create(
                nit=data["nit"],
                company_id=data["company_id"],
                defaults={
                    "name": data['name'],
                    "address": data['address'] if 'address' in data else None,
                    "email": data['email'] if 'email' in data else None,
                    "phone": data['phone'] if 'phone' in data else None
                }
            )
            message = f"Supplier {supplier.name.title()} {'created' if created else 'updated'} successfully in company '{supplier.company.business_name.title()}'."
            result = True
        except Exception as e:
            message = str(e)
        return {'result': result, 'message': message}
