from django.urls import path

from . import cuenta, usuarios, views

app_name = "core"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("cuenta/contrasena/", cuenta.cambiar_contrasena, name="cambiar_contrasena"),
    path("cuenta/renovar-sesion/", cuenta.renovar_sesion, name="renovar_sesion"),
    path("usuarios/", usuarios.lista, name="usuarios"),
    path("usuarios/<int:pk>/reactivar/", usuarios.reactivar, name="reactivar"),
    path("usuarios/<int:pk>/activo/", usuarios.cambiar_activo, name="cambiar_activo"),
]
