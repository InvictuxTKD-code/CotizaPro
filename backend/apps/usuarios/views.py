import hashlib
import logging

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from rest_framework import generics, status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.auditoria.servicio import registrar
from apps.cotizaciones.models import HistorialEstado
from apps.inventario.models import MovimientoInventario

from .models import Rol, Usuario
from .permisos import EsAdministrador

from .serializers import (
    LoginSerializer,
    PerfilSerializer,
    UsuarioSerializer,
    VerificarCorreoSerializer,
    ReenviarCorreoSerializer,
    RecuperarPasswordSerializer,
    SolicitarVerificacionSerializer,
    RestablecerPasswordSerializer,
)

from .verificacion import (
    obtener_usuario_desde_token,
    enviar_correo_verificacion,
)

from .recuperacion import (
    enviar_correo_recuperacion,
    obtener_usuario_recuperacion,
    puede_recuperar,
)


ERROR_CREDENCIALES = "Correo o contraseña incorrectos."


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        correo = ser.validated_data["correo"].lower()
        password = ser.validated_data["password"]

        usuario = Usuario.objects.filter(
            correo=correo
        ).first()

        if usuario and usuario.esta_bloqueado():
            return Response(
                {
                    "detalle": (
                        "Cuenta bloqueada temporalmente por intentos fallidos. "
                        f"Intenta de nuevo en {settings.MINUTOS_BLOQUEO} minutos."
                    )
                },
                status=status.HTTP_423_LOCKED,
            )

        autenticado = (
            authenticate(
                request,
                username=correo,
                password=password
            )
            if usuario else None
        )

        if autenticado is None:
            if usuario and usuario.activo:
                if usuario.registrar_fallo():
                    registrar(
                        "BLOQUEO_CUENTA",
                        "usuario",
                        usuario.pk,
                        usuario,
                        "3 intentos fallidos seguidos",
                        request
                    )

            return Response(
                {"detalle": ERROR_CREDENCIALES},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if (
            autenticado.requiere_verificacion_correo
            and not autenticado.correo_verificado
        ):
            return Response(
                {
                    "detalle": "Debes verificar tu correo electrónico antes de iniciar sesión.",
                    "codigo": "CORREO_NO_VERIFICADO"
                },
                status=status.HTTP_403_FORBIDDEN
            )

        autenticado.registrar_acceso()

        refresh = RefreshToken.for_user(autenticado)
        refresh["rol"] = autenticado.rol
        refresh["nombre"] = autenticado.nombre

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "usuario": PerfilSerializer(autenticado).data
            }
        )


class ReenvioCorreoThrottle(AnonRateThrottle):
    scope = "reenvio_correo"
    rate = "5/min"


class ReenviarCorreoView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ReenvioCorreoThrottle]

    def post(self, request):
        serializer = ReenviarCorreoSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        correo = serializer.validated_data["correo"].strip().lower()

        respuesta = {
            "detalle": (
                "Si existe una cuenta pendiente de "
                "verificación, recibirás un nuevo enlace "
                "en tu correo electrónico."
            )
        }

        identificador = hashlib.sha256(
            correo.encode("utf-8")
        ).hexdigest()

        clave = f"reenvio_correo:{identificador}"

        if not cache.add(clave, True, timeout=60):
            return Response(
                respuesta,
                status=status.HTTP_200_OK
            )

        usuario = Usuario.objects.filter(
            correo=correo,
            activo=True,
            correo_verificado=False,
            requiere_verificacion_correo=True,
        ).first()

        if usuario:
            try:
                enviado = enviar_correo_verificacion(usuario)

                if enviado != 1:
                    logging.getLogger(__name__).warning(
                        "No se pudo enviar el correo de verificación."
                    )

            except OSError:
                logging.getLogger(__name__).warning(
                    "Servicio de correo no disponible."
                )

        return Response(
            respuesta,
            status=status.HTTP_200_OK
        )


class RecuperarPasswordThrottle(AnonRateThrottle):
    scope = "recuperar_password"
    rate = "5/min"


class RestablecerPasswordThrottle(AnonRateThrottle):
    scope = "restablecer_password"
    rate = "10/min"


class RecuperarPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [RecuperarPasswordThrottle]

    def post(self, request):
        serializer = RecuperarPasswordSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        correo = serializer.validated_data["correo"].strip().lower()

        respuesta = {
            "detalle": (
                "Si existe una cuenta habilitada para "
                "recuperación, recibirás un enlace "
                "en tu correo electrónico."
            )
        }

        identificador = hashlib.sha256(
            correo.encode("utf-8")
        ).hexdigest()

        clave = f"recuperar_password:{identificador}"

        if not cache.add(clave, True, timeout=60):
            return Response(
                respuesta,
                status=status.HTTP_200_OK
            )

        usuario = Usuario.objects.filter(
            correo=correo,
            activo=True
        ).first()

        if usuario and puede_recuperar(usuario):
            try:
                enviado = enviar_correo_recuperacion(usuario)

                if enviado != 1:
                    logging.getLogger(__name__).warning(
                        "No se pudo enviar el correo de recuperación."
                    )

            except OSError:
                logging.getLogger(__name__).warning(
                    "Servicio de correo no disponible."
                )

        return Response(
            respuesta,
            status=status.HTTP_200_OK
        )


class RestablecerPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [RestablecerPasswordThrottle]

    def post(self, request):
        serializer = RestablecerPasswordSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data["token"]
        password = serializer.validated_data["password"]

        error = {
            "detalle": (
                "El enlace de recuperación no es válido, "
                "ha expirado o ya fue utilizado."
            )
        }

        usuario = obtener_usuario_recuperacion(token)

        if usuario is None:
            return Response(
                error,
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            validate_password(password, usuario)

        except ValidationError as exc:
            return Response(
                {"password": exc.messages},
                status=status.HTTP_400_BAD_REQUEST
            )

        password_anterior = usuario.password

        usuario.set_password(password)

        with transaction.atomic():
            actualizado = Usuario.objects.filter(
                pk=usuario.pk,
                correo=usuario.correo,
                password=password_anterior,
                activo=True,
                correo_verificado=True,
            ).update(
                password=usuario.password,
                intentos_fallidos=0,
                bloqueado_hasta=None
            )

            if actualizado != 1:
                return Response(
                    error,
                    status=status.HTTP_400_BAD_REQUEST
                )

            registrar(
                "RESTABLECER_PASSWORD",
                "usuario",
                usuario.pk,
                usuario,
                "Contraseña restablecida mediante correo",
                request
            )

        return Response(
            {
                "detalle": (
                    "Contraseña actualizada correctamente. "
                    "Ya puedes iniciar sesión."
                )
            },
            status=status.HTTP_200_OK
        )

class SolicitarVerificacionThrottle(UserRateThrottle):
    scope = "solicitar_verificacion"
    rate = "5/min"


class SolicitarVerificacionView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [SolicitarVerificacionThrottle]

    def post(self, request):
        usuario = request.user

        serializer = SolicitarVerificacionSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        password = serializer.validated_data["password"]

        if not usuario.check_password(password):
            return Response(
                {"detalle": "La contraseña es incorrecta."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not usuario.activo:
            return Response(
                {"detalle": "La cuenta está desactivada."},
                status=status.HTTP_403_FORBIDDEN
            )

        if usuario.correo_verificado:
            return Response(
                {
                    "detalle": (
                        "Tu correo electrónico ya está verificado."
                    )
                },
                status=status.HTTP_200_OK
            )

        clave = f"solicitar_verificacion:{usuario.pk}"

        if not cache.add(clave, True, timeout=60):
            return Response(
                {
                    "detalle": (
                        "Espera un minuto antes de "
                        "solicitar otro correo."
                    )
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        try:
            enviado = enviar_correo_verificacion(usuario)

            if enviado != 1:
                raise OSError("Correo no enviado")

        except OSError:
            cache.delete(clave)

            logging.getLogger(__name__).warning(
                "Servicio de correo no disponible."
            )

            return Response(
                {
                    "detalle": (
                        "No se pudo enviar el correo. "
                        "Intenta nuevamente más tarde."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response(
            {
                "detalle": (
                    "Enviamos un enlace de verificación "
                    "a tu correo electrónico."
                )
            },
            status=status.HTTP_200_OK
        )




class PerfilView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PerfilSerializer

    def get_object(self):
        return self.request.user


class VerificarCorreoView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = VerificarCorreoSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data["token"]
        usuario = obtener_usuario_desde_token(token)

        error = {
            "detalle": (
                "El enlace de verificación no es válido, "
                "ha expirado o ya fue utilizado."
            )
        }

        if usuario is None:
            return Response(
                error,
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            actualizado = Usuario.objects.filter(
                pk=usuario.pk,
                correo=usuario.correo,
                password=usuario.password,
                activo=True,
                correo_verificado=False,
            ).update(
                correo_verificado=True,
                requiere_verificacion_correo=True,
                fecha_verificacion_correo=timezone.now()
                    )

            if actualizado != 1:
                return Response(
                    error,
                    status=status.HTTP_400_BAD_REQUEST
                )

            registrar(
                "VERIFICACION_CORREO",
                "usuario",
                usuario.pk,
                usuario,
                "Correo electrónico verificado",
                request
            )

        return Response(
            {
                "detalle": "Correo electrónico verificado correctamente."
            },
            status=status.HTTP_200_OK
        )


class UsuarioViewSet(viewsets.ModelViewSet):
    permission_classes = [EsAdministrador]
    serializer_class = UsuarioSerializer
    queryset = Usuario.objects.all().order_by("nombre")
    http_method_names = [
        "get",
        "post",
        "patch",
        "delete",
        "head",
        "options"
    ]

    def destroy(self, request, *args, **kwargs):
        u = self.get_object()

        if u.pk == request.user.pk:
            return Response(
                {
                    "detalle": "No puedes eliminar tu propia cuenta."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if (
            u.rol == Rol.ADMINISTRADOR
            and not Usuario.objects.filter(
                rol=Rol.ADMINISTRADOR,
                activo=True
            ).exclude(pk=u.pk).exists()
        ):
            return Response(
                {
                    "detalle": "No se puede eliminar al único administrador activo."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        cliente = getattr(u, "cliente", None)

        con_historial = (
            HistorialEstado.objects.filter(usuario=u).exists()
            or MovimientoInventario.objects.filter(usuario=u).exists()
            or (
                cliente is not None
                and cliente.cotizaciones.exists()
            )
        )

        if con_historial:
            return Response(
                {
                    "detalle": (
                        f"{u.nombre} tiene historial en el sistema "
                        "(cotizaciones, aprobaciones o movimientos), "
                        "por lo que no se puede eliminar sin perder "
                        "trazabilidad. Desactívalo: no podrá iniciar "
                        "sesión y su historial se conserva."
                    )
                },
                status=status.HTTP_409_CONFLICT
            )

        detalle = f"{u.nombre} <{u.correo}> ({u.rol})"
        pk = u.pk

        with transaction.atomic():
            if cliente is not None:
                cliente.delete()

            u.delete()

        registrar(
            "ELIMINAR_USUARIO",
            "usuario",
            pk,
            request.user,
            detalle,
            request
        )

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )