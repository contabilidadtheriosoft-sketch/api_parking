from django.urls import path
from . import views

app_name = "cashclosure"

urlpatterns = [
    path("current/<int:branch_id>/", views.current_closure, name="current_closure"),
    path("open/", views.open_closure, name="open_closure"),
    path("close/", views.close_closure, name="close_closure"),
    path("history/<int:branch_id>/", views.closure_history, name="closure_history"),
]