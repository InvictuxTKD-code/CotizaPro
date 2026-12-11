from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.usuarios.verificacion import enviar_correo_verificacion

from .serializers import RegistroClienteSerializer


class RegistroClienteView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        ser = RegistroClienteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                cliente = ser.save()

                enviado = enviar_correo_verificacion(
                    cliente.usuario
                )

                if enviado != 1:
                    raise OSError("No se pudo enviar el correo.")

        except OSError:
            return Response(
                {
                    "detalle": "No se pudo enviar el correo de verificación. Intenta nuevamente."
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response(
            {
                "id": cliente.pk,
                "correo": cliente.correo_contacto,
                "requiere_verificacion": True,
                "detalle": "Cuenta creada correctamente. Revisa tu correo electrónico para verificarla."
            },
            status=status.HTTP_201_CREATED
        )