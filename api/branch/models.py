from company.models import Company, License as License_Company, Software
from setting.models import Type_Document, Municipality
from django.forms.models import model_to_dict
from django.db import models, transaction
from django.utils.timezone import now
from django.utils import timezone
from datetime import timedelta
import requests, json, env
from datetime import date


class Branch(models.Model):
    business_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    pswwd = models.CharField(max_length=128)
    address = models.CharField(max_length=250)
    phone_1 = models.CharField(max_length=15)
    phone_2 = models.CharField(max_length=15, null=True, blank=True)
    block = models.BooleanField(default=False)
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    opening_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    limited_inventory = models.IntegerField(default=15, null=True, blank=True)
    account_active = models.BooleanField(default=False)
    municipality = models.ForeignKey(
        Municipality, on_delete=models.CASCADE, null=True, blank=True
    )
    discount = models.BooleanField(default=False)
    print_close_box = models.BooleanField(default=False)
    total_spots = models.PositiveIntegerField(default=0)
    car_spots = models.PositiveIntegerField(default=0)
    motorcycle_spots = models.PositiveIntegerField(default=0)

    @property
    def occupied_spots(self) -> int:
        from parkingsession.models import ParkingSessionStatus

        return self.parking_sessions.filter(status=ParkingSessionStatus.OPEN).count()

    @property
    def available_spots(self) -> int:
        return max(self.total_spots - self.occupied_spots, 0)

    @classmethod
    def create_or_update_branch(cls, data):
        result = False
        message = None
        pk_branch = None

        try:
            payload = dict(data)
            company = Company.objects.get(pk=payload["pk_company"])
            license_company = License_Company.objects.get(company=company)
            branch_id = payload.get("branch_id")

            branch_defaults = {
                "business_name": payload["business_name"],
                "pswwd": payload.get("mail_password", "sin_configurar"),
                "address": payload["address"],
                "phone_1": payload["phone_1"],
                "phone_2": payload.get("phone_2"),
                "opening_balance": payload.get("opening_balance", 0),
                "limited_inventory": payload.get("limited_inventory", 15),
                "email": payload["email_branch"],
                "municipality_id": payload.get("municipality", 1),
                "total_spots": payload.get("total_spots", 0),
                "car_spots": payload.get("car_spots", 0),
                "motorcycle_spots": payload.get("motorcycle_spots", 0),
            }

            branch = None
            is_update = False

            if branch_id:
                branch = cls.objects.filter(pk=branch_id).first()
                if not branch:
                    return {
                        "result": False,
                        "message": "La sucursal que intenta actualizar no existe.",
                        "pk_branch": None,
                    }
                is_update = True
            else:
                existing_by_email = cls.objects.filter(
                    email=branch_defaults["email"]
                ).first()
                if existing_by_email and existing_by_email.company_id != company.id:
                    return {
                        "result": False,
                        "message": (
                            f"El correo {branch_defaults['email']} ya está en uso "
                            "por otra sucursal."
                        ),
                        "pk_branch": None,
                    }

                branch = (
                    existing_by_email
                    or cls.objects.filter(company=company).order_by("pk").first()
                )
                is_update = branch is not None

            with transaction.atomic():
                if is_update:
                    for field, value in branch_defaults.items():
                        setattr(branch, field, value)
                    branch.save(update_fields=list(branch_defaults.keys()))

                    pk_branch = branch.pk
                    payload["pk_branch"] = pk_branch
                    result = True
                    message = "Sucursal actualizada exitosamente"
                else:
                    if license_company.branch <= 0:
                        return {
                            "result": False,
                            "message": "Lo sentimos pero ya no puedes crear más sucursales",
                            "pk_branch": None,
                        }

                    branch = cls.objects.create(
                        company=company,
                        print_close_box=True,
                        **branch_defaults,
                    )

                    pk_branch = branch.pk
                    payload["pk_branch"] = pk_branch

                    license_company.branch -= 1
                    license_company.save(update_fields=["branch"])

                    license_res = License.create_or_update_license(payload)
                    if not license_res or not license_res.get("result"):
                        raise RuntimeError(
                            (license_res or {}).get(
                                "message", "Error al crear/actualizar la licencia"
                            )
                        )

                    type_doc = Type_Document.objects.get(code=1)
                    Resolution.objects.create(
                        type_document=type_doc,
                        prefix="SETP",
                        resolution="18760000001",
                        resolution_date="2019-01-19",
                        technical_key="fc8eac422eba16e22ffd8c6f94b3f40a6e38162c",
                        _from=990000000,
                        _to=990000000,
                        generated_to_date=1,
                        date_from="2019-01-19",
                        date_to="2030-01-19",
                        branch=branch,
                    )

                    result = True
                    message = "Sucursal creada exitosamente"

        except Company.DoesNotExist:
            message = "Empresa no encontrada."
        except License_Company.DoesNotExist:
            message = "Licencia de compañía no encontrada."
        except Exception as exc:
            message = str(exc)
            logger.exception("Error en create_or_update_branch: %s", exc)

        return {"result": result, "message": message, "pk_branch": pk_branch}

    
class Resolution(models.Model):
    type_document = models.ForeignKey(Type_Document, on_delete = models.CASCADE)
    prefix = models.CharField(max_length=7)
    resolution = models.BigIntegerField()
    resolution_date = models.DateField()
    technical_key = models.CharField(max_length=250)
    _from = models.IntegerField()
    _to = models.IntegerField()
    generated_to_date = models.IntegerField(default=0)
    date_from = models.DateField()
    date_to = models.DateField()
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE)
    accepted_not_document_type = [99, 4, 5, 27, 28, 9, 10]

from datetime import timedelta
from django.db import models
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class License(models.Model):

    PLAN_CHOICES = (
        ('free', 'Gratuita'),
        ('basic', 'Básico'),
        ('standard', 'Estándar'),
        ('pro', 'Profesional'),
        ('enterprise', 'Empresarial'),
        ('unlimited', 'Ilimitada'),
        ('custom', 'Personalizada'),
    )

    name = models.CharField(max_length=100)
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default='basic')

    qty_docs_invoice = models.IntegerField(default=0)
    qty_docs_payroll = models.IntegerField(default=0)
    qty_docs_radian = models.IntegerField(default=0)
    qty_docs_ds = models.IntegerField(default=0)
    qty_docs_quote = models.IntegerField(default=0)
    qty_docs_shopping = models.IntegerField(default=0)

    qty_docs_total = models.IntegerField(default=0)

    users = models.IntegerField(default=1)

    period = models.DurationField(default=timedelta(days=365))
    start_date = models.DateTimeField(default=timezone.now)

    branch = models.ForeignKey('Branch', on_delete=models.CASCADE)

    price_invoice = models.IntegerField(null=True, blank=True)
    price_payroll = models.IntegerField(null=True, blank=True)
    price_ds = models.IntegerField(null=True, blank=True)
    total_price = models.IntegerField(null=True, blank=True)

    account_active = models.BooleanField(default=False)

    DOCUMENT_FIELDS = {
        "invoice": "qty_docs_invoice",
        "payroll": "qty_docs_payroll",
        "quote": "qty_docs_quote",
        "radian": "qty_docs_radian",
        "ds": "qty_docs_ds",
    }

    def __str__(self):
        return self.name

    # =========================================================
    # SAVE
    # =========================================================
    def save(self, *args, **kwargs):
        if not self.start_date:
            self.start_date = timezone.now()

        quantities = [
            self.qty_docs_invoice,
            self.qty_docs_payroll,
            self.qty_docs_ds,
        ]

        if -1 in quantities:
            self.qty_docs_total = -1
        else:
            self.qty_docs_total = sum(max(q, 0) for q in quantities)

        super().save(*args, **kwargs)

    # =========================================================
    # VALIDACIONES
    # =========================================================
    def is_expired(self):
        return timezone.now() > (self.start_date + self.period)

    def is_unlimited(self, doc_type=None):
        if doc_type:
            field = self.DOCUMENT_FIELDS.get(doc_type)
            return getattr(self, field, 0) == -1
        return self.qty_docs_total == -1

    def has_unlimited_users(self):
        return self.users == -1

    def is_license_valid(self):
        if self.is_expired():
            return False
        if self.qty_docs_total == -1:
            return True
        return self.qty_docs_total > 0

    def days_left(self):
        delta = (self.start_date + self.period) - timezone.now()
        return max(delta.days, 0)

    def license_alert(self):
        days = self.days_left()

        if days <= 0:
            return {
                "type": "expired",
                "show": True,
                "message": "Tu licencia ha vencido. Debes renovarla para continuar usando el sistema."
            }

        if days <= 3:
            return {
                "type": "warning",
                "show": True,
                "message": f"Tu licencia vence en {days} día(s). Evita interrupciones realizando el pago."
            }

        return {"type": "none", "show": False, "message": ""}

    # =========================================================
    # CHECK
    # =========================================================
    @classmethod
    def check_licenses(cls, data):
        try:
            license = cls.objects.get(branch_id=data['branch_id'])
            if not license:
                return {"result": False, "message": "Licencia no encontrada"}

            alert = license.license_alert()

            return {
                'result': True,
                'name': license.name,
                'plan': license.plan,
                'is_expired': license.is_expired(),
                'is_valid': license.is_license_valid(),
                'days_left': license.days_left(),
                'alert': alert,
                'show_payment_alert': alert["show"],
                'qty_docs_invoice': license.qty_docs_invoice,
                'qty_docs_payroll': license.qty_docs_payroll,
                'qty_docs_radian': license.qty_docs_radian,
                'qty_docs_quote': license.qty_docs_quote,
                'qty_docs_ds': license.qty_docs_ds,
                'qty_docs_shopping': license.qty_docs_shopping,
                'users': license.users,
                'price': license.total_price,
            }

        except cls.DoesNotExist:
            return {"result": False, "message": "Licencia no encontrada"}

    # =========================================================
    # USERS
    # =========================================================
    @classmethod
    def discount_users(cls, data):
        try:
            license = cls.objects.get(branch_id=data['branch_id'])

            if license.has_unlimited_users():
                return {"result": True, "message": "Usuarios ilimitados"}

            if license.users <= 0:
                return {"result": False, "message": "No hay más usuarios disponibles"}

            license.users = max(license.users - 1, 0)
            license.save(update_fields=["users"])

            return {"result": True, "message": "Usuario descontado"}

        except cls.DoesNotExist:
            return {"result": False, "message": "Licencia no encontrada"}

    # =========================================================
    # DOCUMENTOS
    # =========================================================
    @classmethod
    def discount_document(cls, data):
        try:
            license = cls.objects.get(branch_id=data['branch_id'])

            if not license.is_license_valid():
                return {"result": False, "message": "Licencia inválida o vencida"}

            doc_type = data.get('type_document')
            field = cls.DOCUMENT_FIELDS.get(doc_type)

            if not field:
                return {"result": False, "message": "Tipo inválido"}

            if license.is_unlimited(doc_type):
                return {"result": True, "message": "Plan ilimitado"}

            current = getattr(license, field, 0)

            if current <= 0:
                return {"result": False, "message": "Sin documentos disponibles"}

            setattr(license, field, current - 1)

            if license.qty_docs_total != -1:
                license.qty_docs_total = max(license.qty_docs_total - 1, 0)

            license.save(update_fields=[field, "qty_docs_total"])

            return {"result": True, "message": "Documento descontado"}

        except cls.DoesNotExist:
            return {"result": False, "message": "Licencia no encontrada"}

    # =========================================================
    # CREAR / ACTUALIZAR
    # =========================================================
    @classmethod
    def create_or_update_license(cls, data):
        try:
            branch = Branch.objects.get(pk=data["pk_branch"])
            print("Datos recibidos:", data)

            # ============================================
            # 🧠 FIX BOOLEAN (CRÍTICO)
            # ============================================
            is_year = data.get("year", True)
            if isinstance(is_year, str):
                is_year = is_year.lower() == "true"

            is_custom = data.get("custom", False)

            # ============================================
            # ⏳ PERIODO Y MULTIPLICADOR
            # ============================================
            period_days = 365 if is_year else 30
            multiplier = 12 if is_year else 1  # Si es anual multiplica por 12 meses, si es mensual es 1

            # Tarifas base oficiales de Evansoft
            DEFAULT_PRICE_INVOICE = 1400
            DEFAULT_PRICE_PAYROLL = 1500
            DEFAULT_PRICE_DS = 1400
            
            # Definimos el costo del usuario según el periodo para mantener consistencia exacta
            COST_USER = 20000 if is_year else 5000  # O ajusta si manejas tarifa fija de usuario por mes/año

            # ============================================
            # 🧩 PLAN PERSONALIZADO
            # ============================================
            # models.py

            if is_custom:
                qty_docs_invoice = max(int(data.get("qty_docs_invoice", 0)), 0) * multiplier
                qty_docs_payroll = max(int(data.get("qty_docs_payroll", 0)), 0) * multiplier
                qty_docs_ds = max(int(data.get("qty_docs_ds", 0)), 0) * multiplier
                custom_users = max(int(data.get("users", 1)), 1)

                price_invoice = max(int(data.get("price_invoice") or DEFAULT_PRICE_INVOICE), DEFAULT_PRICE_INVOICE)
                price_payroll = max(int(data.get("price_payroll") or DEFAULT_PRICE_PAYROLL), DEFAULT_PRICE_PAYROLL)
                price_ds = max(int(data.get("price_ds") or DEFAULT_PRICE_DS), DEFAULT_PRICE_DS)

                COST_USER = 20000
                total_user_cost = custom_users * COST_USER

                # El precio total solo depende de documentos y usuarios (sin costo extra por contabilidad)
                total_price = (
                    (qty_docs_invoice * price_invoice) +
                    (qty_docs_payroll * price_payroll) +
                    (qty_docs_ds * price_ds) +
                    total_user_cost
                )

                print(data,'datos desde la interfaz')
                print(total_price,'total_price')

                calculated_docs_total = qty_docs_invoice + qty_docs_payroll + qty_docs_ds

                license_data = {
                    "name": data.get("name", "Licencia Personalizada"),
                    "plan": "custom",
                    "qty_docs_invoice": int(qty_docs_invoice),
                    "qty_docs_payroll": int(qty_docs_payroll),
                    "qty_docs_ds": int(qty_docs_ds),
                    "qty_docs_radian": 0,
                    "qty_docs_quote": 0,
                    "qty_docs_shopping": 0,
                    "qty_docs_total": int(calculated_docs_total),
                    "users": custom_users,
                    "period": timedelta(days=period_days),
                    "price_invoice": price_invoice,
                    "price_payroll": price_payroll,
                    "price_ds": price_ds,
                    "total_price": int(total_price),
                }

            # ============================================
            # 📦 PLAN PREDEFINIDO
            # ============================================
            else:
                value = cls.set_license(int(data["type_plans"]), False)

                if not value:
                    return {"result": False, "message": "Tipo de plan inválido"}

                if value["qty_docs_total"] == -1:
                    total_price = value.get("total_price", 0)
                else:
                    qty_invoice = value["qty_docs_invoice"] * multiplier
                    qty_payroll = value["qty_docs_payroll"] * multiplier
                    qty_ds = value["qty_docs_ds"] * multiplier

                    total_price = (
                        (qty_invoice * (value["price_invoice"] or DEFAULT_PRICE_INVOICE)) +
                        (qty_payroll * (value["price_payroll"] or DEFAULT_PRICE_PAYROLL)) +
                        (qty_ds * (value["price_ds"] or DEFAULT_PRICE_DS))
                    )

                    value["qty_docs_invoice"] = int(qty_invoice)
                    value["qty_docs_payroll"] = int(qty_payroll)
                    value["qty_docs_ds"] = int(qty_ds)
                    value["qty_docs_total"] = int(qty_invoice + qty_payroll + qty_ds)

                license_data = {
                    **value,
                    "period": timedelta(days=period_days),
                    "total_price": int(total_price)
                }

            # ============================================
            # 💾 GUARDAR / ACTUALIZAR LICENCIA
            # ============================================
            license, created = cls.objects.update_or_create(
                branch=branch,
                defaults={**license_data, "start_date": timezone.now()}
            )

            # ============================================
            # 🔓 ACTIVAR CUENTA EN SUCURSAL
            # ============================================
            branch.account_active = data.get("account_active", False)
            branch.save(update_fields=["account_active"])

            return {
                "result": True,
                "message": "Licencia creada con éxito" if created else "Licencia actualizada con éxito",
                "precio_total": int(total_price),
                "periodo_dias": period_days,
                "modo": "anual" if is_year else "mensual"
            }

        except Branch.DoesNotExist:
            return {"result": False, "message": "La sucursal especificada no existe"}

        except Exception as e:
            return {"result": False, "message": str(e)}

    # =========================================================
    # PLANES (BASE MENSUAL)
    # =========================================================
    @staticmethod
    def set_license(type, year=False):
        COST_INVOICE = 1400
        COST_PAYROLL = 1500
        COST_DS = 1400

        # Mapa centralizado de planes para evitar el if/elif gigante
        plans = {
            1: {
                "name": "Licencia Gratuita",
                "plan": "free",
                "qty_docs_invoice": 5,
                "qty_docs_payroll": 0,
                "qty_docs_ds": 0,
                "qty_docs_total": 0,
                "users": 1,
                "account_active": False,
            },
            2: {
                "name": "Facturación Inicial 24",
                "plan": "basic",
                "qty_docs_invoice": 24,
                "qty_docs_payroll": 0,
                "qty_docs_ds": 0,
                "qty_docs_total": 24,
                "users": 1,
                "account_active": False,
            },
            3: {
                "name": "Facturación Estándar 120",
                "plan": "standard",
                "qty_docs_invoice": 120,
                "qty_docs_payroll": 0,
                "qty_docs_ds": 0,
                "qty_docs_total": 120,
                "users": 1,
                "account_active": True,
            },
            4: {
                "name": "Facturación Plus 1500",
                "plan": "plus",
                "qty_docs_invoice": 1500,
                "qty_docs_payroll": 0,
                "qty_docs_ds": 0,
                "qty_docs_total": 1500,
                "users": 1,
                "account_active": True,
            },
            5: {
                "name": "Facturación Profesional 500",
                "plan": "pro",
                "qty_docs_invoice": 500,
                "qty_docs_payroll": 0,
                "qty_docs_ds": 0,
                "qty_docs_total": 500,
                "users": 1,
                "account_active": True,
            },
            6: {
                "name": "Combo Esencial 24",
                "plan": "combo_basic",
                "qty_docs_invoice": 24,
                "qty_docs_payroll": 2,
                "qty_docs_ds": 0,
                "qty_docs_total": 26,
                "users": 1,
                "account_active": True,
            },
            7: {
                "name": "Combo Avanzado 120",
                "plan": "combo_pro",
                "qty_docs_invoice": 120,
                "qty_docs_payroll": 10,
                "qty_docs_ds": 60,
                "qty_docs_total": 190,
                "users": 1,
                "account_active": True,
            },
            8: {
                "name": "Licencia Corporativa",
                "plan": "enterprise",
                "qty_docs_invoice": 3000,
                "qty_docs_payroll": 50,
                "qty_docs_ds": 1000,
                "qty_docs_total": 4050,
                "users": 10,
                "account_active": True,
            },
            9: {
                "name": "Licencia Ilimitada",
                "plan": "unlimited",
                "qty_docs_invoice": -1,   # 👈 Mantener -1 para ilimitado
                "qty_docs_payroll": -1,  # 👈 Mantener -1 para ilimitado
                "qty_docs_ds": -1,       # 👈 Mantener -1 para ilimitado
                "qty_docs_total": -1,
                "users": -1,             # 👈 Mantener -1 para ilimitado
                "account_active": True,
                "price_invoice": None,
                "price_payroll": None,
                "price_ds": None,
                "total_price": 9600000,
            }
        }

        selected_plan = plans.get(type)
        if not selected_plan:
            return None

        # Inyectar por defecto los valores estándar de radian, quote, shopping y precios unitarios si no están definidos
        defaults = {
            "qty_docs_radian": -1,
            "qty_docs_quote": -1,
            "qty_docs_shopping": -1,
            "price_invoice": COST_INVOICE if selected_plan.get("price_invoice") is not None else None,
            "price_payroll": COST_PAYROLL if selected_plan.get("price_payroll") is not None else None,
            "price_ds": COST_DS if selected_plan.get("price_ds") is not None else None,
        }

        return {**defaults, **selected_plan}

    # =========================================================
    # COSTO
    # =========================================================
    @staticmethod
    def estimated_cost(license):
        if license.qty_docs_total == -1:
            return None

        return (
            max(license.qty_docs_invoice, 0) * (license.price_invoice or 0) +
            max(license.qty_docs_payroll, 0) * (license.price_payroll or 0) +
            max(license.qty_docs_ds, 0) * (license.price_ds or 0)
        )