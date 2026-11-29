from django.urls import path

from . import views

app_name = "carga_masiva"
urlpatterns = [
    path("", views.subir, name="subir"),
    path("<int:pk>/", views.vista_previa, name="vista_previa"),
    path("<int:pk>/errores.csv", views.errores_csv, name="errores_csv"),
    path("<int:pk>/grabar/", views.grabar, name="grabar"),
    path("<int:pk>/cancelar/", views.cancelar, name="cancelar"),
]
