import json
import re
import requests
from django.db import models
from django.utils import timezone
from setting.models import (
    Municipality,
    Type_Document_Identification,
    Type_Liability,
    Type_Organization,
    Type_Regime,
)
import env
from datetime import timedelta

class Company(models.Model):
    type_document_identification = models.ForeignKey(
        Type_Document_Identification, on_delete=models.CASCADE
    )
    type_organization = models.ForeignKey(Type_Organization, on_delete=models.CASCADE)
    type_regime = models.ForeignKey(Type_Regime, on_delete=models.CASCADE)
    type_liability = models.ForeignKey(Type_Liability, on_delete=models.CASCADE)
    municipality = models.ForeignKey(Municipality, on_delete=models.CASCADE)

    documentI = models.BigIntegerField(unique=True)
    business_name = models.CharField(max_length=100)
    merchant_registration = models.CharField(max_length=30)
    address = models.CharField(max_length=250)
    phone = models.CharField(max_length=15)
    email = models.EmailField(max_length=250)
    token = models.CharField(max_length=250)
    production = models.BooleanField(default=False)
    logo = models.ImageField(upload_to="Logo_Company", default="Logo_Company/logo.jpg")
    production_account = models.BooleanField(default=False)
    created = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "company_company"

    def __str__(self) -> str:
        return f"{self.business_name} ({self.documentI})"

    @classmethod
    def create_or_update_company(cls, data):
        from company.services import CompanyProvisioningService

        return CompanyProvisioningService.provision(data)

    @staticmethod
    def register_apidian(data):
        url_api = (
            f"{env.URL_API}/api/ubl2.1/config/"
            f"{data['documentI']}/{Company.dv(data['documentI'])}"
        )
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        try:
            response = requests.post(
                url_api,
                headers=headers,
                data=json.dumps(data),
                timeout=30,
            )
            try:
                response_data = json.loads(response.text)
                print(response_data)
            except json.JSONDecodeError:
                return {
                    "success": False,
                    "message": f"Respuesta inválida de la API DIAN: {response.text}",
                }

            payload_str = str(response_data.get("payload", "")).lower()
            if "duplicate entry" in payload_str and "users_email_unique" in payload_str:
                match = re.search(
                    r"duplicate entry '([^']+)' for key 'users\.users_email_unique'",
                    payload_str,
                )
                email_duplicado = match.group(1) if match else "(desconocido)"

                return {
                    "success": False,
                    "message": (
                        f"El correo {email_duplicado} ya está registrado "
                        "en el sistema de la DIAN"
                    ),
                    "payload": response_data,
                }

            if response.status_code != 200:
                return {
                    "success": False,
                    "message": response_data.get(
                        "message", f"Error HTTP {response.status_code}"
                    ),
                    "payload": response_data,
                }

            # Caso de éxito
            return {
                "success": True,
                "token": response_data.get("token"),
                "message": response_data.get("message", "Registro exitoso"),
            }

        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "message": f"Error de conexión con la API DIAN: {str(e)}",
            }

    @staticmethod
    def dv(rut):
        factores = [3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71]
        rut_ajustado = str(rut).rjust(15, "0")
        s = sum(int(rut_ajustado[14 - i]) * factores[i] for i in range(14)) % 11
        if s > 1:
            return 11 - s
        return s

class Software(models.Model):
	id_software = models.CharField(max_length = 250)
	pin = models.IntegerField()
	company = models.ForeignKey(Company, on_delete = models.CASCADE)

	@classmethod
	def create_or_update_software(cls, data):
	    result = False
	    message = None

	    try:
	        # Validar que la compañía existe
	        company = Company.objects.get(pk=data['pk_company'])

	        # Registrar software en DIAN
	        value = cls.create_software_dian(data)
	        if not value.get('success'):
	            return {'result': False, 'message': 'DIAN software registration failed'}

	        # Crear o actualizar el software asociado a la compañía
	        software, created = cls.objects.update_or_create(
	            company=company,  # El ID de la compañía será la clave
	            defaults={
	                'id_software': data['id'],
	                'pin': data['pin']
	            }
	        )

	        message = "Software updated successfully" if not created else "Software created successfully"
	        result = True

	    except Company.DoesNotExist:
	        message = "Company not found."
	    except Exception as e:
	        message = str(e)

	    return {'result': result, 'message': message}

	@staticmethod
	def create_software_dian(data):
		url = f"{env.URL_API}/api/ubl2.1/config/software"
		payload = json.dumps({
		  "id": data['id'],
		  "pin": data['pin']
		})
		headers = {
		  'Content-Type': 'application/json',
		  'cache-control': 'no-cache',
		  'Connection': 'keep-alive',
		  'Accept-Encoding': 'gzip, deflate',
		  'accept': 'application/json',
		  'X-CSRF-TOKEN': '',
		  'Authorization': f'Bearer {data['token']}'
		}
		response = requests.request("PUT", url, headers=headers, data=payload)
		print(json.loads(response.text))
		return json.loads(response.text)

class License(models.Model):
    company = models.OneToOneField(
        Company,
        on_delete=models.CASCADE,
        related_name="license",
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=100)
    users = models.IntegerField()
    branch = models.IntegerField()
    start_date = models.DateTimeField(null=True, blank=True)
    period = models.DurationField(default=timedelta(days=30))
    created = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.start_date:
            self.start_date = timezone.localtime(timezone.now())
        super().save(*args, **kwargs)

    def is_expired(self):
        expiration_date = self.start_date + self.period
        return timezone.localtime(timezone.now()) > expiration_date

    def days_left(self):
        expiration_date = self.start_date + self.period
        days_left = (expiration_date - timezone.localtime(timezone.now())).days
        return days_left if days_left > 0 else 0

    @staticmethod
    def set_license(type, year):
        value = None
        if type == 1:
            value = {
                "name": "Licencia Gratuita",
                "users": 1,
                "branch": 1,
            }
        elif type == 2:
            value = {
                "name": "Licencia Básica",
                "users": 5,
                "branch": 3,
            }
        elif type == 3:
            value = {
                "name": "Licencia Avanzada",
                "users": 15,
                "branch": 6,
            }
        elif type == 4:
            value = {
                "name": "Licencia Avanzada",
                "users": 20,
                "branch": 1,
            }
        elif type == 5:
            value = {
                "name": "Licencia Ilimitada",
                "users": 999999,
                "branch": 999999,
            }
        return value

    @classmethod
    def create_or_update_license(cls, data):
        result = False
        message = None

        try:
            company = Company.objects.get(pk=data["pk_company"])
            value = cls.set_license(data["type_plans"], data["year"])
            if value is None:
                return {
                    "result": False,
                    "message": "License data could not be retrieved",
                }
            license, created = cls.objects.update_or_create(
                company=company,
                defaults={
                    "name": value["name"],
                    "users": value["users"],
                    "branch": value["branch"],
                },
            )
            message = (
                "License updated successfully"
                if not created
                else "License created successfully"
            )
            result = True
        except Company.DoesNotExist:
            message = "Company not found."
        except Exception as e:
            message = str(e)

        return {"result": result, "message": message}