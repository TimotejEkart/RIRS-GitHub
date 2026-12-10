from django.urls import path

from . import views

urlpatterns = [
    path("vaje/", views.vaje, name="api_vaje"),
    path("plan/", views.plan, name="api_plan"),
    path("plan/treningi/", views.dodaj_planirani_trening, name="api_dodaj_planirani_trening"),
    path("plan/treningi/<int:pk>/status/", views.status_planiranega, name="api_status_planiranega"),
]
