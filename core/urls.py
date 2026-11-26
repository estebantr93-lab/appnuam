from django.urls import path

from . import usuarios, views

app_name = "core"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("usuarios/", usuarios.lista, name="usuarios"),
    path("usuarios/<int:pk>/reactivar/", usuarios.reactivar, name="reactivar"),
    path("usuarios/<int:pk>/activo/", usuarios.cambiar_activo, name="cambiar_activo"),
]
