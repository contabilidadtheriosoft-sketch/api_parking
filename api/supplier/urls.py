from django.urls import path
from .views import *

urlpatterns = [
    path('Create_Or_Update_Supplier/', Create_Or_Update_Supplier, name="Create_Or_Update_Supplier"),
    # path('Get_List_Supplier/', Get_List_Supplier, name="Get_List_Supplier"),
    # path('Get_Supplier/', Get_Supplier, name="Get_Supplier"),
    # path('Delete_Supplier/', Delete_Supplier, name="Delete_Supplier"),
    # path('Get_Supplier_By_Name/', Get_Supplier_By_Name, name="Get_Supplier_By_Name"),
]
