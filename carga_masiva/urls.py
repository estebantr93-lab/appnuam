from django.urls import path

from . import views

app_name = "carga_masiva"
urlpatterns = [
    path("", views.subir, name="subir"),
]
