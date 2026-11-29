from django.urls import path

from . import views

app_name = "calificaciones"
urlpatterns = [
    path("", views.mantenedor, name="mantenedor"),
    path("exportar.csv", views.exportar, name="exportar"),
    path("<int:pk>/", views.detalle, name="detalle"),
    path("ingresar/", views.ingresar, name="ingresar"),
    path("ingreso/paso-1/", views.paso1, name="paso1"),
    path("ingreso/paso-2/", views.paso2, name="paso2"),
    path("ingreso/paso-3/", views.paso3, name="paso3"),
    path("<int:pk>/modificar/", views.modificar, name="modificar"),
    path("<int:pk>/eliminar/", views.eliminar, name="eliminar"),
]
