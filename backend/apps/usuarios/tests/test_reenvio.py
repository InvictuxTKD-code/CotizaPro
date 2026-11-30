import pytest

from django.core.cache import cache
from rest_framework.test import APIClient

from apps.usuarios.models import Usuario


pytestmark = pytest.mark.django_db

URL = "/api/auth/reenviar-correo/"


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def usuario():
    return Usuario.objects.create_user(
        correo="prueba@ejemplo.cl",
        password="ClaveSegura123",
        nombre="Cliente de prueba",
        requiere_verificacion_correo=True,
        correo_verificado=False,
    )


def test_reenvio_correo_pendiente(usuario, mailoutbox):
    api = APIClient()

    r = api.post(
        URL,
        {"correo": usuario.correo},
        format="json"
    )

    assert r.status_code == 200
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == [usuario.correo]
    assert "/verificar-correo?token=" in mailoutbox[0].body


def test_reenvio_correo_inexistente(mailoutbox):
    api = APIClient()

    r = api.post(
        URL,
        {"correo": "inexistente@ejemplo.cl"},
        format="json"
    )

    assert r.status_code == 200
    assert len(mailoutbox) == 0


def test_reenvio_correo_ya_verificado(usuario, mailoutbox):
    usuario.correo_verificado = True
    usuario.save()

    api = APIClient()

    r = api.post(
        URL,
        {"correo": usuario.correo},
        format="json"
    )

    assert r.status_code == 200
    assert len(mailoutbox) == 0


def test_reenvio_correo_cuenta_desactivada(usuario, mailoutbox):
    usuario.activo = False
    usuario.save()

    api = APIClient()

    r = api.post(
        URL,
        {"correo": usuario.correo},
        format="json"
    )

    assert r.status_code == 200
    assert len(mailoutbox) == 0


def test_reenvio_limite_por_correo(usuario, mailoutbox):
    api = APIClient()

    for _ in range(2):
        r = api.post(
            URL,
            {"correo": usuario.correo},
            format="json"
        )

        assert r.status_code == 200

    assert len(mailoutbox) == 1


def test_reenvio_limite_por_ip(usuario):
    api = APIClient()

    for _ in range(5):
        r = api.post(
            URL,
            {"correo": usuario.correo},
            format="json"
        )

        assert r.status_code == 200

    r = api.post(
        URL,
        {"correo": usuario.correo},
        format="json"
    )

    assert r.status_code == 429


def test_reenvio_correo_formato_invalido():
    api = APIClient()

    r = api.post(
        URL,
        {"correo": "correo-invalido"},
        format="json"
    )

    assert r.status_code == 400