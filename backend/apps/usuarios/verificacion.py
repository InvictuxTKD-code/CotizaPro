from urllib.parse import urlencode

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.utils.crypto import salted_hmac, constant_time_compare

from .models import Usuario


SALT = "cotizapro.verificacion.correo"


def firma_usuario(usuario):
    datos = f"{usuario.pk}:{usuario.correo}:{usuario.password}"
    return salted_hmac(SALT, datos, algorithm="sha256").hexdigest()


def generar_token_verificacion(usuario):
    return signing.dumps(
        {
            "usuario_id": usuario.pk,
            "firma": firma_usuario(usuario),
        },
        salt=SALT,
    )


def obtener_usuario_desde_token(token):
    try:
        datos = signing.loads(
            token,
            salt=SALT,
            max_age=settings.CORREO_VERIFICACION_SEGUNDOS,
        )

        usuario = Usuario.objects.get(
            pk=datos["usuario_id"]
        )

        if not usuario.activo:
            return None

        if usuario.correo_verificado:
            return None

        if not usuario.requiere_verificacion_correo:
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


def enviar_correo_verificacion(usuario):
    token = generar_token_verificacion(usuario)

    parametros = urlencode({"token": token})

    enlace = (
        f"{settings.FRONTEND_URL.rstrip('/')}"
        f"/verificar-correo?{parametros}"
    )

    asunto = "Verifica tu correo electrónico - CotizaPro"

    mensaje = (
        f"Hola {usuario.nombre},\n\n"
        "Gracias por registrarte en CotizaPro.\n\n"
        "Para verificar tu correo electrónico, "
        "ingresa al siguiente enlace:\n\n"
        f"{enlace}\n\n"
        "Este enlace tiene una vigencia de una hora.\n\n"
        "Si no solicitaste esta cuenta, "
        "puedes ignorar este mensaje.\n\n"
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