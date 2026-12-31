from django.forms.models import model_to_dict
from company.models import Company
from decimal import Decimal, ROUND_HALF_UP
from templates_emails import LICENSE_EMAIL
from django.utils.timezone import now
from django.db import IntegrityError
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from django.utils import timezone
from django.conf import settings
from calendar import monthrange
from django.db.models import Q
from setting.models import *
from django.db import models
from email import encoders
from io import BytesIO
import numpy as np
import requests
import smtplib
import pdfkit
import qrcode
import uuid
import json
import env
import os

class NpEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, Decimal):
            return float(obj)  # o str(obj) si prefieres texto
        return super(NpEncoder, self).default(obj)


class Role(models.Model):
    code = models.IntegerField(default=0, null=True, blank=True)
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return f"Cod: {self.code} - Rol: {self.name}"

    @classmethod
    def get_all_roles(cls):
        return [model_to_dict(role) for role in cls.objects.all()]
        

class SingleSessionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        employee_id = request.session.get('employee_id')
        session_key = request.session.get('active_session_key')

        if employee_id and session_key:
            try:
                employee = Employee.objects.get(id=employee_id)

                if employee.active_session_key != session_key:
                    request.session.flush()
            except Employee.DoesNotExist:
                request.session.flush()

        return self.get_response(request)


class Employee(models.Model):
    from branch.models import Branch, License
    type_worker = models.ForeignKey(Type_Worker, on_delete=models.CASCADE)
    sub_type_worker = models.ForeignKey(Sub_Type_Worker, on_delete=models.CASCADE)
    payroll_type_document_identification = models.ForeignKey(Type_Document_Identification, on_delete=models.CASCADE)
    municipality = models.ForeignKey(Municipality, on_delete=models.CASCADE)
    type_contract = models.ForeignKey(Type_Contract, on_delete=models.CASCADE)
    high_risk_pension = models.BooleanField(default=False)
    identification_number = models.BigIntegerField()
    surname = models.CharField(max_length=120)
    second_surname = models.CharField(max_length=120, null=True, blank=True)
    first_name = models.CharField(max_length=120)
    middle_name = models.CharField(max_length=120, null=True, blank=True)
    address = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=15, null=True, blank=True)
    user = models.CharField(max_length=120)
    psswd = models.CharField(max_length=20)
    integral_salarary = models.BooleanField(default=False)
    active = models.BooleanField(default=False)
    salary = models.IntegerField()
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="employees")
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="branch")
    admision_date = models.DateField(default=now)
    create_box = models.BooleanField(default = True)
    active_session_key = models.CharField(max_length=255, null=True, blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    last_login_at = models.DateTimeField(null=True, blank=True)

    @staticmethod
    def norm_str(value):
        if value is None:
            return None
        val = str(value).strip().lower()
        return val or None

    @classmethod
    def get_employee(cls, data):
        result = False
        employee = None
        customer = {}
        try:
            employee = cls.objects.get(id = data['employee_id'])
            print(employee)

            type_worker_name = employee.type_worker.name
            payroll_type_document_identification_name = employee.payroll_type_document_identification.name
            type_contract_name = employee.type_contract.name
            municipality_name = employee.municipality.name
            sub_type_worker_name = employee.sub_type_worker.name
            branch_name = employee.branch.business_name
            role_name = employee.role.name

            employee = model_to_dict(employee)
            payment = model_to_dict(Payment.get_payment({'employee_id':data['employee_id']}))

            employee['type_worker_name'] = type_worker_name
            employee['role_name'] = role_name
            employee['sub_type_worker_name'] = sub_type_worker_name
            employee['payroll_type_document_identification_name'] = payroll_type_document_identification_name
            employee['type_contract_name'] = type_contract_name
            employee['municipality_name'] = municipality_name
            employee['branch_name'] = branch_name
            name_bank = Bank.objects.get(id = payment['bank_name']).name
            name_account_type = Account_Type.objects.get(id = payment['account_type']).name
            payment['name_bank'] = name_bank
            payment['name_account_type'] = name_account_type
            employee['payment'] = payment

            message = "Successfully"
            result = True
        except Exception as e:
            message = str(e)
        return {"result": result, "message": message, 'employee': employee}

    @classmethod
    def create_or_update_employee(cls, data):
        from django.db.models import Q
        from django.forms.models import model_to_dict
        from django.utils import timezone
        from branch.models import Branch, License

        result = False
        message = None
        employee_id = None

        try:
            print("\n=== Datos recibidos ===")
            print(data)

            branch_id = data.get("branch_id")
            branch_target = data.get("branch_change") or branch_id

            license = License.objects.get(branch_id=branch_id)

            actor_id = data.get("employee_action") or data.get("employee_id")
            actor_id_value = int(actor_id) if actor_id else None
            print("Actor (employee_id / employee_action):", actor_id_value)

            email = data.get("email")
            identification_number = data.get("identification_number")
            username = str(data.get("user", "")).lower()

            # 🔥 VALIDAR SUCURSAL
            if not Branch.objects.filter(id=branch_target).exists():
                raise Exception(f"La sucursal con ID {branch_target} no existe")

            # 🔥 OBTENER RELACIONES
            type_worker = Type_Worker.objects.get(pk=data.get("type_worker_id", 1))
            sub_type_worker = Sub_Type_Worker.objects.get(pk=data.get("sub_type_worker_id", 1))
            doc_type = Type_Document_Identification.objects.get(
                pk=data.get("payroll_type_document_identification_id", 1)
            )
            municipality = Municipality.objects.get(pk=data.get("municipality_id"))
            type_contract = Type_Contract.objects.get(pk=data.get("type_contract_id"))
            role = Role.objects.get(pk=data.get("role"))

            # 🔥 BUSCAR EMPLEADO OBJETIVO SIN ROMPER POR MÚLTIPLES FILAS
            match_filter = Q(identification_number=identification_number)
            if email:
                match_filter |= Q(email=email)
            if username:
                match_filter |= Q(user=username)

            matches = cls.objects.filter(match_filter).order_by("id")
            employee = matches.first()
            print("Coincidencias encontradas:", matches.count(), "-> usando:", employee)

            # =========================================================
            # 🔥 UPDATE
            # =========================================================
            if employee:
                employee.identification_number = identification_number
                employee.branch_id = branch_target
                employee.type_worker = type_worker
                employee.sub_type_worker = sub_type_worker
                employee.payroll_type_document_identification = doc_type
                employee.municipality = municipality
                employee.type_contract = type_contract
                employee.high_risk_pension = data.get("high_risk_pension", False)
                employee.surname = data.get("surname")
                employee.second_surname = data.get("second_surname")
                employee.first_name = data.get("first_name")
                employee.middle_name = data.get("middle_name")
                employee.address = data.get("address")
                employee.email = email
                employee.phone = data.get("phone")
                employee.user = username
                employee.psswd = data.get("psswd")
                employee.integral_salarary = data.get("integral_salarary", False)
                employee.salary = data.get("salary")
                employee.role = role
                employee.active = True
                if data.get("admision_date"):
                    employee.admision_date = data.get("admision_date")

                employee.save()
                created = False

            # =========================================================
            # 🔥 CREATE
            # =========================================================
            else:
                if license.users <= 0:
                    raise Exception("No hay más usuarios disponibles en la licencia")

                employee = cls.objects.create(
                    identification_number=identification_number,
                    branch_id=branch_target,
                    type_worker=type_worker,
                    sub_type_worker=sub_type_worker,
                    payroll_type_document_identification=doc_type,
                    municipality=municipality,
                    type_contract=type_contract,
                    high_risk_pension=data.get("high_risk_pension", False),
                    surname = cls.norm_str(data.get("surname")),
                    second_surname = cls.norm_str(data.get("second_surname")),
                    first_name = cls.norm_str(data.get("first_name")),
                    middle_name = cls.norm_str(data.get("middle_name")),
                    address=data.get("address"),
                    email=email,
                    phone=data.get("phone"),
                    user=username,
                    psswd=data.get("psswd"),
                    integral_salarary=data.get("integral_salarary", False),
                    salary=data.get("salary"),
                    role=role,
                    active=True,
                    admision_date=data.get("admision_date") or timezone.localdate(),
                )

                License.discount_users(data)
                created = True

            # =========================================================
            # 🔥 POST PROCESO
            # =========================================================
            employee_id = employee.id

            actor_employee = (
                cls.objects.filter(id=actor_id_value).first() if actor_id_value else employee
            ) or employee

            employee_data = model_to_dict(employee)
            employee_action_data = model_to_dict(actor_employee)

            branch = employee.branch
            action = "created" if created else "updated"

            # 🔥 HISTORIAL (si lo activas, usa employee_action_data)
            # Movement_History.create_history(
            #     employee_action=cls.clean_json(employee_action_data),
            #     employee_data=cls.clean_json(employee_data),
            #     action=action,
            #     branch=branch,
            # )

            result = True
            message = (
                "Empleado creado exitosamente"
                if created
                else "Empleado actualizado exitosamente"
            )

        except cls.DoesNotExist:
            message = "El empleado no existe"

        except IntegrityError as inte:
            print("IntegrityError:", repr(inte), getattr(inte, "__cause__", None))
            err_text = str(inte).lower()
            if "email" in err_text:
                message = "El correo electrónico ya está en uso por otro empleado"
            elif "user" in err_text:
                message = "El nombre de usuario ya está en uso por otro empleado"
            elif "identification" in err_text:
                message = "El número de identificación ya está en uso por otro empleado"
            else:
                message = f"El empleado ya se encuentra registrado ({inte})"

        except Exception as e:
            print("❌ EXCEPCIÓN GENERAL:", repr(e))
            message = f"Error: {str(e)}"

        return {
            "result": result,
            "message": message,
            "employee_id": employee_id,
        }

    @classmethod
    def login(cls, data):
        from branch.models import Branch, License
        result = False
        message = None
        values = {}
        try:
            employee = cls.objects.get(
                user=data.get('user').lower(),
                psswd=data.get('psswd'),
                branch_id__company__documentI=data.get('documentI')
            )
            values['employee'] = model_to_dict(employee)
            values['branch'] = model_to_dict(Branch.objects.get(id = employee.branch_id))
            values['list_branch'] = [
                {
                    "id": i.id,
                    "business_name": i.business_name,
                }
                for i in Branch.objects.filter(company__documentI=data.get('documentI'))
            ]
            result = True
            message = "Successfully"
        except cls.DoesNotExist:
            result = False
            message = "Usuario, contraseña o documento de empresa inválidos."

        return {
            'result': result,
            'message': message,
            'data':values
        }