from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Supplier

@api_view(['POST'])
def Create_Or_Update_Supplier(request):
    return Response(Supplier.create_or_update_supplier(request.data))


# @api_view(['POST'])
# def Get_List_Supplier(request):
#     page = request.data['page']
#     per_page = request.data['per_page']
#     search = request.data['search'] if 'search' in request.data else ""
#     company_id = request.data['company_id']
#     try:
#         page = int(page)
#         per_page = int(per_page)
#     except ValueError:
#         return Response({'result': False, 'message': "⚠️ Los parámetros de paginación deben ser números enteros."})
#     return Response(Supplier.get_list_supplier(company_id, page, per_page, search))

# @api_view(['GET'])
# def Get_Supplier(request):
#     return Response(Supplier.get_supplier(request.data))

# @api_view(['DELETE'])
# def Delete_Supplier(request):
#     return Response(Supplier.delete_supplier(request.data))

# @api_view(['POST'])
# def Get_Supplier_By_Name(request):
#     return Response(Supplier.get_supplier_by_name(request.data))
