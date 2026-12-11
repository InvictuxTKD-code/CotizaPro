from datetime import date

from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.usuarios.permisos import EsAdministrador

from .servicio import PERIODOS, calcular_indicadores


class DashboardView(APIView):
    permission_classes = [EsAdministrador]

    def get(self, request):
        inicio = request.query_params.get("desde")
        fin = request.query_params.get("hasta")

        if inicio is not None or fin is not None:

            if not inicio or not fin:
                raise ValidationError({
                    "detalle": "Selecciona la fecha inicial y final."
                })

            try:
                desde = date.fromisoformat(inicio)
                hasta = date.fromisoformat(fin)

                if desde.isoformat() != inicio or hasta.isoformat() != fin:
                    raise ValueError()

            except ValueError:
                raise ValidationError({
                    "detalle": "Usa fechas válidas con formato AAAA-MM-DD."
                })

            if desde > hasta:
                raise ValidationError({
                    "detalle": "La fecha inicial no puede ser posterior a la final."
                })

            if hasta > timezone.localdate():
                raise ValidationError({
                    "detalle": "No se pueden consultar fechas futuras."
                })

            return Response(
                calcular_indicadores(
                    fecha_desde=desde,
                    fecha_hasta=hasta
                )
            )

        try:
            dias = int(request.query_params.get("dias", 90))

        except ValueError:
            dias = 90

        return Response(
            calcular_indicadores(
                dias if dias in PERIODOS else 90
            )
        )