from django.urls import path

from parkingsession import views

app_name = "parkingsession"

urlpatterns = [
    path("", views.session_list, name="session_list"),
    path("occupancy/<int:branch_id>/", views.occupancy_summary, name="occupancy_summary"),
    path("check-in/temporary/", views.check_in_temporary_view, name="check_in_temporary"),
    path("check-out/temporary/", views.check_out_temporary_view, name="check_out_temporary"),
    path("pay/", views.pay_session_view, name="pay_session"),
]