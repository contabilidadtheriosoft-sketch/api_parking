import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import logging

from django.db import transaction
from django.utils import timezone

import env
from branch.models import Branch
from company.models import Company, Software, License
from customer.models import Customer
from employee.models import Employee
from setting.models import (
    Municipality,
    Type_Document_Identification,
    Type_Liability,
    Type_Organization,
    Type_Regime,
)
from supplier.models import Supplier
from templates_emails import WELCOME_EMAIL

logger = logging.getLogger(__name__)


class ProvisioningError(Exception):
    pass


class CompanyProvisioningService:
    @classmethod
    def provision(cls, data):
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                return {
                    "result": False,
                    "message": "Error: los datos no son un JSON válido",
                    "pk_company": None,
                }

        payload = dict(data)  # evita mutar el dict original del caller
        company_id = payload.get("documentI")
        if not company_id:
            return {
                "result": False,
                "message": "El número de documento es obligatorio",
                "pk_company": None,
            }

        employee_raw = payload.get("employee")
        if isinstance(employee_raw, str):
            employee_raw = json.loads(employee_raw)
        employee_raw = dict(employee_raw or {})

        user = employee_raw.get("user")
        psswd = employee_raw.get("psswd")
        if not payload.get("account_type", False) and (not user or not psswd):
            return {
                "result": False,
                "message": "Usuario y contraseña del empleado son obligatorios",
                "pk_company": None,
            }

        try:
            catalogs = cls._load_catalogs(payload)

            # 1. Registro externo antes de abrir la transacción DB
            dian_res = Company.register_apidian(payload)
            print(dian_res)
            if not dian_res.get("success"):
                return {
                    "result": False,
                    "message": dian_res.get("message", "Error en registro DIAN"),
                    "pk_company": None,
                }

            payload["token"] = dian_res["token"]

            # 2. Persistencia atómica (si falla algo, rollback limpio, sin borrar a mano)
            with transaction.atomic():
                company, created = Company.objects.update_or_create(
                    documentI=company_id,
                    defaults={
                        **catalogs,
                        "business_name": payload["business_name"].lower(),
                        "merchant_registration": payload["merchant_registration"],
                        "address": payload["address"],
                        "phone": payload["phone"],
                        "email": payload["email"],
                        "token": payload["token"],
                        "created": timezone.now(),
                    },
                )
                pk_company = company.pk
                payload["pk_company"] = pk_company

                cls._run_step(Software.create_or_update_software, payload, "software")
                cls._run_step(License.create_or_update_license, payload, "licencia")

                branch_res = cls._run_step(
                    Branch.create_or_update_branch, payload, "sucursal"
                )
                branch_id = branch_res.get("pk_branch")

                if employee_raw:
                    employee_payload = {
                        **employee_raw,
                        "company_id": pk_company,
                        "branch_id": branch_id,
                    }
                    emp_res = cls._run_step(
                        Employee.create_or_update_employee, employee_payload, "empleado"
                    )
                    payload["employee_id"] = emp_res.get("employee_id")

                customer_raw = payload.get("customer") or {}
                if isinstance(customer_raw, str):
                    customer_raw = json.loads(customer_raw)
                cls._run_step(
                    Customer.create_or_update_customer,
                    {**customer_raw, "company_id": pk_company},
                    "cliente",
                )

                # supplier_raw = payload.get("supplier") or {}
                # if isinstance(supplier_raw, str):
                #     supplier_raw = json.loads(supplier_raw)
                # cls._run_step(
                #     Supplier.create_or_update_supplier,
                #     {**supplier_raw, "company_id": pk_company},
                #     "proveedor",
                # )

                # # 3. Correo solo después del commit real
                # if not payload.get("account_type", False):
                #     branch_email = (
                #         Branch.objects.filter(id=branch_id)
                #         .values_list("email", flat=True)
                #         .first()
                #     )
                #     if branch_email:
                #         transaction.on_commit(
                #             lambda: cls._send_welcome_email(
                #                 company_id=company_id,
                #                 recipient=str(branch_email).strip(),
                #                 user=user,
                #                 psswd=psswd,
                #             )
                #         )

            msg = (
                "Compañía creada correctamente"
                if created
                else "Compañía actualizada correctamente"
            )
            return {"result": True, "message": msg, "pk_company": pk_company}

        except ProvisioningError as exc:
            logger.exception("Fallo aprovisionando compañía %s", company_id)
            return {"result": False, "message": f"Error: {exc}", "pk_company": None}
        except Exception as exc:
            logger.exception("Error inesperado aprovisionando compañía %s", company_id)
            return {"result": False, "message": f"Error: {exc}", "pk_company": None}

    @staticmethod
    def _load_catalogs(data: dict) -> dict:
        lookups = [
            ("type_document_identification", Type_Document_Identification, "type_document_identification_id", "Tipo de documento"),
            ("type_organization", Type_Organization, "type_organization_id", "Tipo de organización"),
            ("type_regime", Type_Regime, "type_regime_id", "Tipo de régimen"),
            ("type_liability", Type_Liability, "type_liability_id", "Tipo de responsabilidad"),
            ("municipality", Municipality, "municipality_id", "Municipio"),
        ]
        result = {}
        for field, model, key, label in lookups:
            try:
                result[field] = model.objects.get(code=data[key])
            except model.DoesNotExist as exc:
                raise ProvisioningError(f"{label} no encontrado") from exc
        return result

    @staticmethod
    def _run_step(fn, payload: dict, label: str) -> dict:
        res = fn(payload)
        if not res or not res.get("result"):
            raise ProvisioningError(
                (res or {}).get("message") or f"Error al crear {label}"
            )
        return res

    @staticmethod
    def _send_welcome_email(company_id, recipient: str, user: str, psswd: str) -> None:
        try:
            login_url = (
                f"{env.URL_INTERFAZ}/Logins_account_free/{company_id}/{user}/{psswd}/"
            )
            body = (
                WELCOME_EMAIL.replace("$(nit)", str(company_id))
                .replace("$(user_email)", str(user))
                .replace("$(user_password)", str(psswd))
                .replace("$(url_login)", login_url)
            )
            msg = MIMEMultipart()
            msg["From"] = env.USER_EMAIL
            msg["To"] = recipient
            msg["Subject"] = "¡Gracias por unirte a Evansoft!"
            msg.attach(MIMEText(body, "html"))

            with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as smtp:
                smtp.starttls()
                smtp.login(env.USER_EMAIL, env.PSSWD_EMAIL)
                smtp.sendmail(env.USER_EMAIL, [recipient], msg.as_string())
        except Exception:
            logger.exception("Error enviando correo de bienvenida a %s", recipient)