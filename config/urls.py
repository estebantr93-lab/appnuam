from django.urls import include, path

urlpatterns = [
    path("", include("core.urls")),
    path("calificaciones/", include("calificaciones.urls")),
    path("carga/", include("carga_masiva.urls")),
    path("auditoria/", include("auditoria.urls")),
]

handler403 = "core.errores.error_403"
handler404 = "core.errores.error_404"
handler500 = "core.errores.error_500"
