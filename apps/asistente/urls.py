from django.urls import path

from . import views

app_name = "asistente"

urlpatterns = [
    path("", views.mensaje, name="mensaje"),
    path("reiniciar/", views.reiniciar, name="reiniciar"),
]
