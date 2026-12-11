from urllib.parse import urlencode

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.utils.crypto import salted_hmac, constant_time_compare

from .models import Usuario


SALT = "cotizapro.recuperacion.password"


def puede_recuperar(usuario):
    return (
        usuario.activo
        and usuario.has_usable_password()
        and usuario.correo_verificado
    )


def firma_usuario(usuario):
    datos = f"{usuario.pk}:{usuario.correo}:{usuario.password}"
    return salted_hmac(
        SALT, datos, algorithm="sha256"
    ).hexdigest()


def generar_token_recuperacion(usuario):
    return signing.dumps(
        {
            "usuario_id": usuario.pk,
            "firma": firma_usuario(usuario),
        },
        salt=SALT,
    )


def obtener_usuario_recuperacion(token):
    try:
        datos = signing.loads(
            token,
            salt=SALT,
            max_age=settings.RECUPERACION_PASSWORD_SEGUNDOS,
        )

        usuario = Usuario.objects.get(
            pk=datos["usuario_id"]
        )

        if not puede_recuperar(usuario):
            return None

        if not constant_time_compare(
            datos["firma"], firma_usuario(usuario)
        ):
            return None

        return usuario

    except (
        signing.BadSignature,
        Usuario.DoesNotExist,
        KeyError,
        TypeError,
        ValueError,
    ):
        return None


def enviar_correo_recuperacion(usuario):
    if not puede_recuperar(usuario):
        return 0

    token = generar_token_recuperacion(usuario)
    parametros = urlencode({"token": token})

    enlace = (
        f"{settings.FRONTEND_URL.rstrip('/')}"
        f"/restablecer-password?{parametros}"
    )

    asunto = "Recupera tu contraseña - CotizaPro"

    mensaje = (
        f"Hola {usuario.nombre},\n\n"
        "Recibimos una solicitud para restablecer "
        "la contraseña de tu cuenta CotizaPro.\n\n"
        "Ingresa al siguiente enlace para crear "
        "una nueva contraseña:\n\n"
        f"{enlace}\n\n"
        "Este enlace tiene una vigencia de 30 minutos.\n\n"
        "Si no solicitaste este cambio, puedes "
        "ignorar este mensaje.\n\n"
        "Saludos,\n"
        "Equipo CotizaPro"
    )

    return send_mail(
        asunto,
        mensaje,
        settings.DEFAULT_FROM_EMAIL,
        [usuario.correo],
        fail_silently=False,
    )