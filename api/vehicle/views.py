import json

from django.db import IntegrityError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from branch.models import Branch
from vehicle.models import Vehicle, VehicleType


@require_GET
def Get_All_Vehicle_Type(request):
    return JsonResponse(VehicleType.get_all_vehicle_type(), safe=False)

def _parse_json_body(request):
    if not request.body:
        return {}
    return json.loads(request.body.decode("utf-8"))


def _serialize_vehicle(vehicle: Vehicle) -> dict:
    return {
        "id": vehicle.id,
        "branch_id": vehicle.branch_id,
        "plate": vehicle.plate,
        "vehicle_type": vehicle.vehicle_type,
        "vehicle_type_label": vehicle.get_vehicle_type_display(),
        "created_at": vehicle.created_at.isoformat() if vehicle.created_at else None,
    }


@require_GET
def vehicle_list(request):
    branch_id = request.GET.get("branch_id")
    plate = request.GET.get("plate")

    qs = Vehicle.objects.select_related("branch").order_by("-created_at")

    if branch_id:
        qs = qs.filter(branch_id=branch_id)
    if plate:
        clean_plate = plate.strip().upper().replace(" ", "")
        qs = qs.filter(plate__icontains=clean_plate)

    return JsonResponse(
        {
            "result": True,
            "count": qs.count(),
            "vehicles": [_serialize_vehicle(v) for v in qs],
        }
    )


@require_GET
def vehicle_detail(request, vehicle_id: int):
    vehicle = get_object_or_404(Vehicle, pk=vehicle_id)
    return JsonResponse({"result": True, "vehicle": _serialize_vehicle(vehicle)})


@csrf_exempt
@require_POST
def vehicle_create(request):
    try:
        data = _parse_json_body(request)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"result": False, "message": "JSON inválido en el cuerpo de la petición."},
            status=400,
        )

    branch_id = data.get("branch_id")
    plate = (data.get("plate") or "").strip().upper().replace(" ", "")
    vehicle_type = data.get("vehicle_type", VehicleType.CAR)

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

    try:
        vehicle = Vehicle.objects.create(
            branch=branch,
            plate=plate,
            vehicle_type=vehicle_type,
        )
    except IntegrityError:
        return JsonResponse(
            {
                "result": False,
                "message": f"El vehículo con placa {plate} ya existe en esta sucursal.",
            },
            status=409,
        )

    return JsonResponse(
        {
            "result": True,
            "message": "Vehículo registrado correctamente.",
            "vehicle": _serialize_vehicle(vehicle),
        },
        status=201,
    )