from django.urls import path

from . import views

app_name = "auditoria"
urlpatterns = [
    path("log/", views.log, name="log"),
]
