from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    LoginView,
    PerfilView,
    VerificarCorreoView,
    ReenviarCorreoView,
)

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("me/", PerfilView.as_view(), name="me"),
    path(
        "verificar-correo/",
        VerificarCorreoView.as_view(),
        name="verificar_correo"
    ),
    path(
        "reenviar-correo/",
        ReenviarCorreoView.as_view(),
        name="reenviar_correo"
    ),
]