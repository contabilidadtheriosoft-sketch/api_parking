import json
from decimal import Decimal, InvalidOperation

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from branch.models import Branch
from employee.models import Employee
from parkingsession.models import (
    ParkingSession,
    ParkingSessionStatus,
    ParkingSessionType,
)
from vehicle.models import VehicleType


def _parse_json_body(request):
    if not request.body:
        return {}
    return json.loads(request.body.decode("utf-8"))


def _serialize_session(session: ParkingSession) -> dict:
    return {
        "id": session.id,
        "ticket_code": session.ticket_code,
        "branch_id": session.branch_id,
        "vehicle_id": session.vehicle_id,
        "session_type": session.session_type,
        "plate": session.plate,
        "vehicle_type": session.vehicle_type,
        "vehicle_type_label": session.get_vehicle_type_display(),
        "status": session.status,
        "status_label": session.get_status_display(),
        "entry_at": session.entry_at.isoformat() if session.entry_at else None,
        "exit_at": session.exit_at.isoformat() if session.exit_at else None,
        "duration_minutes": session.duration_minutes,
        "employee_entry_id": session.employee_entry_id,
        "employee_exit_id": session.employee_exit_id,
        "amount_due": str(session.amount_due),
        "amount_paid": str(session.amount_paid),
        "notes": session.notes,
    }


@require_GET
def occupancy_summary(request, branch_id: int):
    branch = get_object_or_404(Branch, pk=branch_id)
    open_sessions = ParkingSession.objects.filter(
        branch=branch,
        status=ParkingSessionStatus.OPEN,
    ).order_by("-entry_at")

    return JsonResponse(
        {
            "result": True,
            "branch_id": branch.id,
            "business_name": branch.business_name,
            "total_spots": branch.total_spots,
            "car_spots": branch.car_spots,
            "motorcycle_spots": branch.motorcycle_spots,
            "occupied_spots": branch.occupied_spots,
            "available_spots": branch.available_spots,
            "open_sessions": [_serialize_session(s) for s in open_sessions],
        }
    )


@require_GET
def session_list(request):
    branch_id = request.GET.get("branch_id")
    status = request.GET.get("status")
    session_type = request.GET.get("session_type")
    plate = request.GET.get("plate")

    qs = ParkingSession.objects.select_related("branch", "vehicle").order_by("-entry_at")

    if branch_id:
        qs = qs.filter(branch_id=branch_id)
    if status:
        qs = qs.filter(status=status)
    if session_type:
        qs = qs.filter(session_type=session_type)
    if plate:
        clean_plate = ParkingSession.normalize_plate(plate)
        qs = qs.filter(plate__icontains=clean_plate)

    return JsonResponse(
        {
            "result": True,
            "count": qs.count(),
            "sessions": [_serialize_session(s) for s in qs],
        }
    )


@csrf_exempt
@require_POST
def check_in_temporary_view(request):
    try:
        data = _parse_json_body(request)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"result": False, "message": "JSON inválido en el cuerpo de la petición."},
            status=400,
        )

    branch_id = data.get("branch_id")
    plate = data.get("plate")
    vehicle_type = data.get("vehicle_type", VehicleType.CAR)
    employee_id = data.get("employee_id")
    notes = data.get("notes")

    if not branch_id or not plate:
        return JsonResponse(
            {"result": False, "message": "branch_id y plate son obligatorios."},
            status=400,
        )

    if vehicle_type not in VehicleType.values:
        return JsonResponse(
            {
                "result": False,
                "message": f"vehicle_type inválido. Valores permitidos: {list(VehicleType.values)}",
            },
            status=400,
        )

    branch = get_object_or_404(Branch, pk=branch_id)
    employee = (
        get_object_or_404(Employee, pk=employee_id) if employee_id is not None else None
    )

    res = ParkingSession.check_in_temporary(
        branch=branch,
        plate=plate,
        vehicle_type=vehicle_type,
        employee=employee,
        notes=notes,
    )

    status_code = 201 if res.get("result") else 409
    payload = dict(res)
    session = payload.pop("session", None)
    payload["session"] = _serialize_session(session) if session else None
    return JsonResponse(payload, status=status_code)


@csrf_exempt
@require_POST
def check_out_temporary_view(request):
    try:
        data = _parse_json_body(request)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"result": False, "message": "JSON inválido en el cuerpo de la petición."},
            status=400,
        )

    ticket_code = data.get("ticket_code")
    branch_id = data.get("branch_id")
    plate = data.get("plate")
    employee_id = data.get("employee_id")

    branch = get_object_or_404(Branch, pk=branch_id) if branch_id is not None else None
    employee = (
        get_object_or_404(Employee, pk=employee_id) if employee_id is not None else None
    )

    kwargs = {
        "ticket_code": ticket_code,
        "branch": branch,
        "plate": plate,
        "employee": employee,
    }

    try:
        if "grace_minutes" in data and data["grace_minutes"] is not None:
            kwargs["grace_minutes"] = int(data["grace_minutes"])
        if "rate_per_hour" in data and data["rate_per_hour"] is not None:
            kwargs["rate_per_hour"] = Decimal(str(data["rate_per_hour"]))
        if "amount_paid" in data and data["amount_paid"] is not None:
            kwargs["amount_paid"] = Decimal(str(data["amount_paid"]))
    except (ValueError, TypeError, InvalidOperation):
        return JsonResponse(
            {
                "result": False,
                "message": "Parámetros numéricos inválidos (grace_minutes, rate_per_hour, amount_paid).",
            },
            status=400,
        )

    res = ParkingSession.check_out_temporary(**kwargs)

    status_code = 200 if res.get("result") else 404
    payload = dict(res)
    session = payload.pop("session", None)
    payload["session"] = _serialize_session(session) if session else None
    return JsonResponse(payload, status=status_code)