from django.urls import path

from . import views

urlpatterns = [
    path("treningi/", views.treningi, name="treningi"),
    path("treningi/kopiraj/<int:kopiraj>/", views.treningi, name="kopiraj_trening"),
    path("statistika/misice/", views.zemljevid_misic, name="zemljevid_misic"),
    path("statistika/misice/<int:sportnik_id>/", views.zemljevid_misic, name="zemljevid_misic_sportnika"),
    path("plan/", views.plan_treningov, name="plan_treningov"),
    path("plan/<int:sportnik_id>/", views.plan_sportnika, name="plan_sportnika"),
    path("plan/trening/<int:pk>/status/", views.oznaci_planirani_trening, name="oznaci_planirani_trening"),
    path("plan/trening/<int:pk>/izbrisi/", views.izbrisi_planirani_trening, name="izbrisi_planirani_trening"),
]
