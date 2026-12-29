from django.urls import path
from .views import *

urlpatterns = [
    path('Create_Company/', Create_Company, name="Create_Company"),
]