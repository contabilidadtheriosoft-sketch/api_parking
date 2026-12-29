from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.core.exceptions import ObjectDoesNotExist
from django.forms.models import model_to_dict
from django.utils.timezone import now
from employee.models import Employee
from company.models import Company
from django.conf import settings
from django.db.models import Q
from setting.models import *
from django.db import models
import pdfplumber
import base64
import json
import env 
import re
import os

class Customer(models.Model):
    identification_number = models.BigIntegerField()
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=120)
    address = models.CharField(max_length=250)
    email = models.EmailField()
    merchant_registration = models.CharField(max_length=20, null=True, blank=True, default="0000000-00")
    type_document_identification = models.ForeignKey(Type_Document_Identification, on_delete=models.CASCADE)
    type_organization = models.ForeignKey(Type_Organization, on_delete=models.CASCADE)
    type_regime = models.ForeignKey(Type_Regime, on_delete=models.CASCADE)
    type_liability = models.ForeignKey(Type_Liability, on_delete=models.CASCADE)
    municipality = models.ForeignKey(Municipality, on_delete=models.CASCADE)
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"CC_NIT: {self.identification_number} | Name: {self.name} | Company: {self.company.business_name}"

    @classmethod
    def get_all_evangeli(cls, data):
        return [model_to_dict(i) for i in cls.objects.filter(company_id = data['company_id'])]

    @staticmethod
    def base64_a_pdf(base64_str):
        carpeta_destino = os.path.join(settings.MEDIA_ROOT, "PDF")
        nombre_archivo = "rut.pdf"
        ruta_completa = os.path.join(carpeta_destino, nombre_archivo)
        os.makedirs(carpeta_destino, exist_ok=True)
        with open(ruta_completa, "wb") as archivo_pdf:
            archivo_pdf.write(base64.b64decode(base64_str))
        url_archivo = f"{settings.MEDIA_URL}PDF/{nombre_archivo}"
        return f"http://26.246.95.16:8000{url_archivo}"

    @staticmethod
    def dv(rut):
        factores = [3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71]
        rut_ajustado=str(rut).rjust( 15, '0')
        s = sum(int(rut_ajustado[14-i]) * factores[i] for i in range(14)) % 11
        if s > 1:
            return 11 - s
        else:
            return s

    @classmethod
    def create_customer_by_rut(cls, data):
        result = False
        message = None
        try:
            cls.base64_a_pdf(data['rut'])
            carpeta_destino = os.path.join(settings.MEDIA_ROOT, "PDF")
            nombre_archivo = "rut.pdf"
            ruta_completa = os.path.join(carpeta_destino, nombre_archivo)
            with pdfplumber.open(ruta_completa) as pdf:
                first_page = pdf.pages[0]
                text = first_page.extract_text()

            lines = text.split("\n")
            nit = None
            name = None
            phone1 = None
            phone2 = None
            address = None
            email = None
            type_organization = None
            municipality = None

            for i, line in enumerate(lines):
                if "Número de Identificación Tributaria (NIT)" in line:
                    if i + 1 < len(lines):
                        nit_line = lines[i + 1]
                        match = re.search(r"\d{7,9}", nit_line.replace(' ', ''))
                        if match:
                            nit = match.group().strip()

                if "Tipo de contribuyente" in line:
                    if i + 1 < len(lines):
                        nit_line = lines[i + 1]
                        match = re.search(r"\d+", nit_line)
                        type_organization = match.group(0)

                if "39. Departamento" in line:
                    if i + 1 < len(lines):
                        nit_line = lines[i + 1]
                        match = re.search(r"([A-Za-zÁ-Úá-úñÑ\s]+)\s(\d+)\s(\d+)\s([A-Za-zÁ-Úá-úñÑ\s]+)((?:\s\d+)+)", nit_line)
                        if match:
                            codigo_departamento = f"{match.group(2)}{match.group(3)}"
                            numeros_municipio = re.findall(r"\d+", match.group(5))
                            codigo = codigo_departamento + "".join(numeros_municipio)
                            municipality = codigo

                if type_organization == '1':
                    if "35. Razón social" in line:
                        if i + 1 < len(lines):
                            name = lines[i + 1]
                            print(name)
                else:
                    if "31. Primer apellido " in line:
                        if i + 1 < len(lines):
                            name = lines[i + 1]


                if "Teléfono 1" in line:
                    match = re.search(r"Teléfono 1\s*([\d\s]+)", line)
                    if match:
                        phone1 = ''.join(re.findall(r'\d', match.group(1)))
                        if len(phone1) == 9:
                            phone1 = f"604{phone1[:7]}"
                        else:
                            phone1 = phone1[:9]

                if "Teléfono 2" in line:
                    match = re.search(r"Teléfono 2\s*([\d\s]+)", line)
                    if match:
                        phone2 = ''.join(re.findall(r'\d', match.group(1)))

                if "Dirección principal" in line:
                    if i + 1 < len(lines):
                        nit_line = lines[i + 1]
                        address = nit_line
                if "Correo electrónico" in line:
                    if "Correo electrónico" in line:
                        match = re.search(r"Correo electrónico\s*([\w\.-]+@[\w\.-]+\.\w+)", line)
                        if match:
                            email = match.group(1)
                        else:
                            email = lines[i + 1].split(' ')[0]
                
            print({
                    "name": name,
                    "phone": phone1,
                    "address": address,
                    "email": email,
                    "merchant_registration": "1234567-89",
                    "type_document_identification": Type_Document_Identification.objects.get(code = 3 if type_organization != '1' else 6),
                    "type_organization": Type_Organization.objects.get(code = 2 if type_organization != '1' else 1),
                    "type_regime": Type_Regime.objects.get(code = 2 if type_organization != '1' else 1),
                    "type_liability": Type_Liability.objects.get(code = 112),
                    "municipality": Municipality.objects.get(code = 1)
                })
            employee = Employee.objects.get(id = data['employee_id'])
            customer, created = cls.objects.update_or_create(
                identification_number = nit,
                company_id = data["company_id"],
                defaults = {
                    "name": name,
                    "phone": phone1,
                    "address": address,
                    "email": email,
                    "merchant_registration": "1234567-89",
                    "type_document_identification": Type_Document_Identification.objects.get(code = 3 if type_organization != '1' else 6),
                    "type_organization": Type_Organization.objects.get(code = 2 if type_organization != '1' else 1),
                    "type_regime": Type_Regime.objects.get(code = 1 if type_organization != '1' else 1),
                    "type_liability": Type_Liability.objects.get(code = 112),
                    "municipality": Municipality.objects.get(code = 1),
                    "employee_id": data['employee_id']
                }
            )
            company = employee.branch.company
            employee = model_to_dict(employee)
            customer = model_to_dict(customer)
            Movement_History.create_history(employee, customer, "created" if created else 'updated', company)
            result = True
            message = "created" if created else 'updated'
        except Exception as e:
            message = str(e)
        return {'result':result, 'message':message}
        

    @classmethod
    def create_or_update_customer(cls, data):
        result = False
        message = None
        try:
            company = Company.objects.get(id=data.get("company_id"))
            print(data,'Datos customer')
            employee = None
            if data.get("employee_id"):
                employee = Employee.objects.filter(id=data.get("employee_id")).first()

            customer, created = cls.objects.update_or_create(
                identification_number=data.get("identification_number"),
                company_id=data.get("company_id"),
                defaults={
                    "name": data.get("name", ""),
                    "phone": data.get("phone", "1234567"),
                    "address": data.get("address", "NO APLICA"),
                    "email": data.get("email") or (employee.branch.email if hasattr(employee, "branch") else "sin@email.com"),
                    "merchant_registration": data.get("merchant_registration") or "0000000-00",
                    "type_document_identification": Type_Document_Identification.objects.get(code=int(data.get("type_document_identification", 3))),
                    "type_organization": Type_Organization.objects.get(code=int(data.get("type_organization", 2))),
                    "type_regime": Type_Regime.objects.get(code=int(data.get("type_regime", 2))),
                    "type_liability": Type_Liability.objects.get(code=int(data.get("type_liability", 112))),
                    "municipality": Municipality.objects.get(code=int(data.get("municipality", 1))),
                    "employee_id": data.get("employee_id"),
                }
            )
            message = f"✅ Cliente '{customer.name.title()}' {'creado' if created else 'actualizado'} en la empresa '{customer.company.business_name.title()}'."
            result = True
            # Movement_History.create_history(model_to_dict(employee), model_to_dict(customer), "created" if created else 'updated', company)
        except KeyError as e:
            message = f"🚨 Faltan datos requeridos: {str(e)}"
        except (Company.DoesNotExist, Employee.DoesNotExist) as e:
            message = f"🚫 Objeto relacionado no encontrado: {str(e)}"
        except Exception as e:
            message = f"⚠️ Error inesperado: {str(e)}"
        return {"result": result, "message": message}

    @classmethod
    def get_all_customer(cls, company_id, page=1, per_page=50, search = None):
        try:
            filters = Q(company_id = company_id)
            if search:
                filters &= Q(name__icontains=search) | Q(identification_number__icontains=search)
            customers = cls.objects.filter(filters).values(
                'id','identification_number','name','phone','address','email'
            )
            paginator = Paginator(customers, per_page)
            try:
                customer_paginated = paginator.page(page)
            except PageNotAnInteger:
                customer_paginated = paginator.page(1)
            except EmptyPage:
                customer_paginated = []

            return {
                'result': True,
                'customer': list(customer_paginated),
                'total_products': paginator.count,
                'total_pages': paginator.num_pages,
                'current_page': page
            }
        except Company.DoesNotExist:
            return {'result': False, 'message': f"Error: La sucursal con ID {company_id} no existe."}
        except Exception as e:
            return {'result': False, 'message': str(e)}

    @classmethod
    def get_customer(cls, data):
        result = False
        message = None
        customer = {}
        print(data)
        try:
            customer = cls.objects.get(company_id = data['company_id'], identification_number = data['identification_number'])
            type_document_identification_name = customer.type_document_identification.name
            type_organization_name = customer.type_organization.name
            type_regime_name = customer.type_regime.name
            type_liability_name = customer.type_liability.name
            type_liability = customer.type_liability.code
            municipality_name = customer.municipality.name
            customer = model_to_dict(customer)
            customer['type_document_identification_name'] = type_document_identification_name
            customer['type_organization_name'] = type_organization_name
            customer['type_regime_name'] = type_regime_name
            customer['type_liability_name'] = type_liability_name
            customer['type_liability'] = type_liability
            customer['municipality_name'] = municipality_name
            message = "Successfully"
            result = True
        except Exception as e:
            message = str(e)
        return {"result": result, "message": message, 'customer': customer}

    @classmethod
    def get_customer_by_name(cls, data):
        result = False
        message = None
        customer = {}
        try:
            customer = cls.objects.filter(company_id = data['company_id'], name__icontains = data['name']).values()
            message = "Successfully"
            result = True
        except Exception as e:
            message = str(e)
        return {"result": result, "message": message, 'customer': customer}

    @classmethod
    def delete_customer(cls, data):
        success = False
        message = None
        customer_data = {}

        try:
            # Obtener empleado y compañía
            employee = Employee.objects.get(id=data['employee_id'])
            company = employee.branch.company
            customer = cls.objects.get(id=data['customer_id'], company=company)
            customer_data = model_to_dict(customer)
            employee_data = model_to_dict(employee)
            customer.delete()
            Movement_History.create_history(employee_data, customer_data, 'deleted', company)
            message = "Cliente eliminado exitosamente."
            success = True
        except Exception as e:
            message = str(e)
        return {"result": success, "message": message, "customer": customer_data}

class Movement_History(models.Model):
    ACTION_CHOICES = [
        ('created', 'Creado'),
        ('updated', 'Actualizado'),
        ('deleted', 'Eliminado'),
    ]

    employee = models.JSONField(help_text="Toda la información del movimiento en formato JSON")
    customer = models.JSONField(help_text="Toda la información del movimiento en formato JSON")
    date = models.DateField(default=now)
    time = models.TimeField(default=now)
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, null=True, blank=True)

    @classmethod
    def create_history(cls, employee_data, consumer_data, action, company):
        if action not in dict(cls.ACTION_CHOICES):
            raise ValueError(f"Acción inválida: {action}")
        try:
            instance = cls.objects.create(
                employee=employee_data,
                customer=consumer_data,
                action=action,
                date=now().date(),
                time=now().time(),
                company=company,
            )
            print("📘 Movimiento registrado:", instance)
            return instance
        except Exception as e:
            print(e)
            print("❌ Error al crear el historial:", e)
            return None
