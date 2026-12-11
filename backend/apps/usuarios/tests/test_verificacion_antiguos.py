import pytest

from urllib.parse import urlparse, parse_qs
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.usuarios.models import Usuario
from apps.usuarios.recuperacion import puede_recuperar


pytestmark = pytest.mark.django_db

URL = "/api/auth/solicitar-verificacion/"


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def usuario():
    return Usuario.objects.create_user(
        correo="antiguo@ejemplo.cl",
        password="ClaveSegura123",
        nombre="Usuario antiguo",
        correo_verificado=False,
        requiere_verificacion_correo=False,
    )


@pytest.fixture
def api(usuario):
    cliente = APIClient()

    r = cliente.post(
        "/api/auth/login/",
        {
            "correo": usuario.correo,
            "password": "ClaveSegura123"
        },
        format="json"
    )

    assert r.status_code == 200

    cliente.credentials(
        HTTP_AUTHORIZATION=f"Bearer {r.data['access']}"
    )

    return cliente


def solicitar(api):
    return api.post(
        URL,
        {"password": "ClaveSegura123"},
        format="json"
    )


def test_solicitud_requiere_autenticacion():
    cliente = APIClient()

    r = solicitar(cliente)

    assert r.status_code == 401


def test_usuario_antiguo_puede_solicitar(
    api, usuario, mailoutbox
):
    r = solicitar(api)

    assert r.status_code == 200
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == [usuario.correo]

    usuario.refresh_from_db()

    assert not usuario.correo_verificado
    assert not usuario.requiere_verificacion_correo


def test_rechaza_password_incorrecta(api, mailoutbox):
    r = api.post(
        URL,
        {"password": "Incorrecta123"},
        format="json"
    )

    assert r.status_code == 400
    assert len(mailoutbox) == 0


def test_usuario_verificado_no_recibe_otro_correo(
    api, usuario, mailoutbox
):
    usuario.correo_verificado = True
    usuario.save()

    r = solicitar(api)

    assert r.status_code == 200
    assert len(mailoutbox) == 0


def test_limite_solicitudes(api, mailoutbox):
    assert solicitar(api).status_code == 200
    assert solicitar(api).status_code == 429

    assert len(mailoutbox) == 1


def test_usuario_antiguo_completa_verificacion(
    api, usuario, mailoutbox
):
    assert solicitar(api).status_code == 200

    enlace = next(
        linea.strip()
        for linea in mailoutbox[0].body.splitlines()
        if "/verificar-correo?token=" in linea
    )

    token = parse_qs(
        urlparse(enlace).query
    )["token"][0]

    r = APIClient().post(
        "/api/auth/verificar-correo/",
        {"token": token},
        format="json"
    )

    usuario.refresh_from_db()

    assert r.status_code == 200
    assert usuario.correo_verificado
    assert usuario.requiere_verificacion_correo
    assert usuario.fecha_verificacion_correo is not None
    assert puede_recuperar(usuario)


def test_perfil_informa_estado_verificacion(api):
    r = api.get("/api/auth/me/")

    assert r.status_code == 200
    assert r.data["correo_verificado"] is False
    assert r.data["requiere_verificacion_correo"] is False


def test_reenvio_publico_no_permite_usuario_antiguo(
    usuario, mailoutbox
):
    r = APIClient().post(
        "/api/auth/reenviar-correo/",
        {"correo": usuario.correo},
        format="json"
    )

    assert r.status_code == 200
    assert len(mailoutbox) == 0