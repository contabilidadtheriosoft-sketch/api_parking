from django.urls import path

from vehicle import views

app_name = "vehicle"

urlpatterns = [
    path("", views.vehicle_list, name="vehicle_list"),
    path("create/", views.vehicle_create, name="vehicle_create"),
    path("<int:vehicle_id>/", views.vehicle_detail, name="vehicle_detail"),
    path("Get_All_Vehicle_Type/", views.Get_All_Vehicle_Type, name="Get_All_Vehicle_Type"),
]