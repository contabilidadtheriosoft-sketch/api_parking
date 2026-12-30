from django.urls import path
from .views import *

urlpatterns = [
    path('Login/', Login, name="Login"),
]