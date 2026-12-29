from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Company

@api_view(['POST'])
def Create_Company(request):
    return Response(Company.create_or_update_company(request.data))