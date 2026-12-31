import json
from decimal import Decimal, InvalidOperation
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from branch.models import Branch
from employee.models import Employee
from .models import CashClosure, CashClosureStatus, q_money


def _serialize_closure(c: CashClosure) -> dict:
    return {
        "id": c.id,
        "branch_id": c.branch_id,
        "status": c.status,
        "status_label": c.get_status_display(),
        "opened_at": c.opened_at.isoformat() if c.opened_at else None,
        "closed_at": c.closed_at.isoformat() if c.closed_at else None,
        "employee_open_id": c.employee_open_id,
        "employee_close_id": c.employee_close_id,
        "opening_balance": str(c.opening_balance),
        "total_billed": str(c.total_billed),
        "total_collected": str(c.total_collected),
        "expected_cash": str(c.expected_cash),
        "declared_cash": str(c.declared_cash) if c.declared_cash is not None else None,
        "difference": str(c.difference),
        "paid_count": c.paid_count,
        "pending_count": c.pending_count,
        "grace_count": c.grace_count,
        "open_count": c.open_count,
        "notes": c.notes,
    }


@require_GET
def current_closure(request, branch_id: int):
    branch = get_object_or_404(Branch, pk=branch_id)
    closure = CashClosure.objects.filter(branch=branch, status=CashClosureStatus.OPEN).first()
    if not closure:
        return JsonResponse(
            {"result": True, "has_open_shift": False, "closure": None, "preview": None}
        )

    preview = CashClosure.compute_preview(branch, closure.opened_at, timezone.now())
    preview_serialized = {k: (str(v) if isinstance(v, Decimal) else v) for k, v in preview.items()}
    preview_serialized["expected_cash"] = str(q_money(closure.opening_balance + preview["total_collected"]))

    return JsonResponse(
        {
            "result": True,
            "has_open_shift": True,
            "closure": _serialize_closure(closure),
            "preview": preview_serialized,
        }
    )


@csrf_exempt
@require_POST
def open_closure(request):
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"result": False, "message": "JSON inválido."}, status=400)

    branch_id = data.get("branch_id")
    if not branch_id:
        return JsonResponse({"result": False, "message": "branch_id es obligatorio."}, status=400)

    try:
        opening_balance = q_money(data.get("opening_balance", "0.00"))
    except (InvalidOperation, ValueError):
        return JsonResponse({"result": False, "message": "opening_balance inválido."}, status=400)

    branch = Branch.objects.filter(pk=branch_id).first()
    if not branch:
        return JsonResponse(
            {"result": False, "message": f"No existe la sucursal con id={branch_id}."},
            status=404,
        )

    emp_id = data.get("employee_id")
    employee = None
    if emp_id is not None:
        employee = Employee.objects.filter(pk=emp_id).first()
        if not employee:
            return JsonResponse(
                {"result": False, "message": f"No existe el empleado con id={emp_id}."},
                status=404,
            )

    reset_folio = bool(data.get("reset_folio", False))
    shift_name = (data.get("shift_name") or ShiftName.CUSTOM).strip().lower()
    shift_label = data.get("shift_label") or data.get("notes") or ""

    ok, msg, closure = CashClosure.open_shift(
        branch=branch,
        opening_balance=opening_balance,
        employee=employee,
        notes=data.get("notes"),
        reset_folio=reset_folio,
        shift_name=shift_name,
        shift_label=shift_label,
    )
    return JsonResponse(
        {"result": ok, "message": msg, "closure": _serialize_closure(closure) if closure else None},
        status=201 if ok else 409,
    )

@csrf_exempt
@require_POST
def close_closure(request):
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"result": False, "message": "JSON inválido."}, status=400)

    branch_id = data.get("branch_id")
    if not branch_id or data.get("declared_cash") is None:
        return JsonResponse(
            {"result": False, "message": "branch_id y declared_cash son obligatorios."},
            status=400,
        )

    try:
        declared_cash = q_money(data["declared_cash"])
    except (InvalidOperation, ValueError):
        return JsonResponse({"result": False, "message": "declared_cash inválido."}, status=400)

    branch = Branch.objects.filter(pk=branch_id).first()
    if not branch:
        return JsonResponse(
            {"result": False, "message": f"No existe la sucursal con id={branch_id}."},
            status=404,
        )

    emp_id = data.get("employee_id")
    employee = None
    if emp_id is not None:
        employee = Employee.objects.filter(pk=emp_id).first()
        if not employee:
            return JsonResponse(
                {"result": False, "message": f"No existe el empleado con id={emp_id}."},
                status=404,
            )

    raw_reset = data.get("reset_folio_on_next_shift")
    if raw_reset is None and "reset_folio" in data:
        raw_reset = data.get("reset_folio")

    reset_folio_next = None
    if raw_reset is not None:
        if isinstance(raw_reset, bool):
            reset_folio_next = raw_reset
        elif isinstance(raw_reset, (int, float)):
            reset_folio_next = bool(raw_reset)
        elif isinstance(raw_reset, str):
            norm = raw_reset.strip().lower()
            if norm in {"true", "1", "yes", "si", "sí"}:
                reset_folio_next = True
            elif norm in {"false", "0", "no"}:
                reset_folio_next = False
            else:
                return JsonResponse(
                    {"result": False, "message": "reset_folio_on_next_shift inválido."},
                    status=400,
                )
        else:
            return JsonResponse(
                {"result": False, "message": "reset_folio_on_next_shift inválido."},
                status=400,
            )

    ok, msg, closure = CashClosure.close_shift(
        branch=branch,
        declared_cash=declared_cash,
        employee=employee,
        notes=data.get("notes"),
        reset_folio_on_next_shift=reset_folio_next,
    )
    return JsonResponse(
        {"result": ok, "message": msg, "closure": _serialize_closure(closure) if closure else None},
        status=200 if ok else 409,
    )


@require_GET
def closure_history(request, branch_id: int):
    branch = get_object_or_404(Branch, pk=branch_id)
    qs = CashClosure.objects.filter(branch=branch, status=CashClosureStatus.CLOSED)[:50]
    return JsonResponse(
        {"result": True, "count": qs.count(), "closures": [_serialize_closure(c) for c in qs]}
    )