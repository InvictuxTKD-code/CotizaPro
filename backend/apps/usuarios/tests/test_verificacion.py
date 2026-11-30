import pytest
from rest_framework.test import APIClient
from apps.auditoria.models import RegistroAuditoria
from apps.usuarios.models import Usuario
from apps.usuarios.verificacion import (
    generar_token_verificacion,
    obtener_usuario_desde_token,
    enviar_correo_verificacion,
)


pytestmark = pytest.mark.django_db


@pytest.fixture
def usuario():
    return Usuario.objects.create_user(
        correo="prueba@ejemplo.cl",
        password="ClaveSegura123",
        nombre="Cliente de prueba",
        requiere_verificacion_correo=True,
    )


def test_token_verificacion_valido(usuario):
    token = generar_token_verificacion(usuario)

    resultado = obtener_usuario_desde_token(token)

    assert resultado == usuario


def test_token_verificacion_alterado(usuario):
    token = generar_token_verificacion(usuario)

    resultado = obtener_usuario_desde_token(
        token + "alterado"
    )

    assert resultado is None


def test_token_verificacion_vencido(usuario, settings):
    settings.CORREO_VERIFICACION_SEGUNDOS = -1

    token = generar_token_verificacion(usuario)

    assert obtener_usuario_desde_token(token) is None


def test_cuenta_ya_verificada(usuario):
    token = generar_token_verificacion(usuario)

    usuario.correo_verificado = True
    usuario.save()

    assert obtener_usuario_desde_token(token) is None


def test_cambio_de_correo_invalida_token(usuario):
    token = generar_token_verificacion(usuario)

    usuario.correo = "nuevo@ejemplo.cl"
    usuario.save()

    assert obtener_usuario_desde_token(token) is None


def test_envio_correo_verificacion(usuario, mailoutbox):
    resultado = enviar_correo_verificacion(usuario)

    assert resultado == 1
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == [usuario.correo]
    assert "/verificar-correo?token=" in mailoutbox[0].body

URL_VERIFICACION = "/api/auth/verificar-correo/"


def test_endpoint_verifica_correo(usuario):
    api = APIClient()
    token = generar_token_verificacion(usuario)

    respuesta = api.post(
        URL_VERIFICACION,
        {"token": token},
        format="json"
    )

    usuario.refresh_from_db()

    assert respuesta.status_code == 200
    assert usuario.correo_verificado is True
    assert usuario.fecha_verificacion_correo is not None

    assert RegistroAuditoria.objects.filter(
        accion="VERIFICACION_CORREO",
        entidad_id=usuario.pk
    ).exists()


def test_endpoint_rechaza_token_reutilizado(usuario):
    api = APIClient()
    token = generar_token_verificacion(usuario)

    primera = api.post(
        URL_VERIFICACION,
        {"token": token},
        format="json"
    )

    segunda = api.post(
        URL_VERIFICACION,
        {"token": token},
        format="json"
    )

    assert primera.status_code == 200
    assert segunda.status_code == 400


def test_endpoint_rechaza_token_alterado(usuario):
    api = APIClient()
    token = generar_token_verificacion(usuario)

    respuesta = api.post(
        URL_VERIFICACION,
        {"token": token + "alterado"},
        format="json"
    )

    usuario.refresh_from_db()

    assert respuesta.status_code == 400
    assert usuario.correo_verificado is False


def test_endpoint_rechaza_token_vencido(usuario, settings):
    settings.CORREO_VERIFICACION_SEGUNDOS = -1

    api = APIClient()
    token = generar_token_verificacion(usuario)

    respuesta = api.post(
        URL_VERIFICACION,
        {"token": token},
        format="json"
    )

    assert respuesta.status_code == 400


def test_endpoint_rechaza_solicitud_sin_token():
    api = APIClient()

    respuesta = api.post(
        URL_VERIFICACION,
        {},
        format="json"
    )

    assert respuesta.status_code == 400


def test_endpoint_rechaza_usuario_desactivado(usuario):
    api = APIClient()
    token = generar_token_verificacion(usuario)

    usuario.activo = False
    usuario.save()

    respuesta = api.post(
        URL_VERIFICACION,
        {"token": token},
        format="json"
    )

    assert respuesta.status_code == 400