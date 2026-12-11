import pytest
from django.core.cache import cache
from rest_framework.test import APIClient
from apps.auditoria.models import RegistroAuditoria
from apps.usuarios.models import Usuario
from apps.usuarios.recuperacion import (
    generar_token_recuperacion,
    obtener_usuario_recuperacion,
    enviar_correo_recuperacion,
)
from apps.usuarios.verificacion import (
    generar_token_verificacion,
)


pytestmark = pytest.mark.django_db


@pytest.fixture
def usuario():
    return Usuario.objects.create_user(
        correo="prueba@ejemplo.cl",
        password="ClaveSegura123",
        nombre="Cliente de prueba",
        correo_verificado=True,
        requiere_verificacion_correo=True,
    )


def test_token_recuperacion_valido(usuario):
    token = generar_token_recuperacion(usuario)

    assert obtener_usuario_recuperacion(token) == usuario


def test_token_recuperacion_alterado(usuario):
    token = generar_token_recuperacion(usuario)

    assert obtener_usuario_recuperacion(
        token + "alterado"
    ) is None


def test_token_recuperacion_vencido(usuario, settings):
    settings.RECUPERACION_PASSWORD_SEGUNDOS = -1

    token = generar_token_recuperacion(usuario)

    assert obtener_usuario_recuperacion(token) is None


def test_cambio_password_invalida_token(usuario):
    token = generar_token_recuperacion(usuario)

    usuario.set_password("NuevaClaveSegura456")
    usuario.save()

    assert obtener_usuario_recuperacion(token) is None


def test_cuenta_desactivada_no_recupera(usuario):
    token = generar_token_recuperacion(usuario)

    usuario.activo = False
    usuario.save()

    assert obtener_usuario_recuperacion(token) is None


def test_cuenta_no_verificada_no_recupera(usuario):
    usuario.correo_verificado = False
    usuario.save()

    token = generar_token_recuperacion(usuario)

    assert obtener_usuario_recuperacion(token) is None


def test_token_verificacion_no_permite_recuperar(usuario):
    token = generar_token_verificacion(usuario)

    assert obtener_usuario_recuperacion(token) is None


def test_envio_correo_recuperacion(usuario, mailoutbox):
    resultado = enviar_correo_recuperacion(usuario)

    assert resultado == 1
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == [usuario.correo]

    assert "/restablecer-password?token=" in (
        mailoutbox[0].body
    )


def test_cambio_correo_invalida_recuperacion(usuario):
    token = generar_token_recuperacion(usuario)

    usuario.correo = "nuevo@ejemplo.cl"
    usuario.save()

    assert obtener_usuario_recuperacion(token) is None


def test_usuario_antiguo_sin_verificar_no_recupera(usuario):
    usuario.correo_verificado = False
    usuario.requiere_verificacion_correo = False
    usuario.save()

    token = generar_token_recuperacion(usuario)

    assert obtener_usuario_recuperacion(token) is None

URL_RECUPERAR = "/api/auth/recuperar-password/"
URL_RESTABLECER = "/api/auth/restablecer-password/"
NUEVA_CLAVE = "NuevaClaveSegura456"


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()
    yield
    cache.clear()


def datos_restablecimiento(token):
    return {
        "token": token,
        "password": NUEVA_CLAVE,
        "confirmar_password": NUEVA_CLAVE
    }


def test_solicitar_recuperacion(usuario, mailoutbox):
    api = APIClient()

    r = api.post(
        URL_RECUPERAR,
        {"correo": usuario.correo},
        format="json"
    )

    assert r.status_code == 200
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == [usuario.correo]


def test_recuperacion_correo_inexistente(mailoutbox):
    api = APIClient()

    r = api.post(
        URL_RECUPERAR,
        {"correo": "inexistente@ejemplo.cl"},
        format="json"
    )

    assert r.status_code == 200
    assert len(mailoutbox) == 0


def test_recuperacion_cuenta_pendiente(usuario, mailoutbox):
    usuario.correo_verificado = False
    usuario.save()

    api = APIClient()

    r = api.post(
        URL_RECUPERAR,
        {"correo": usuario.correo},
        format="json"
    )

    assert r.status_code == 200
    assert len(mailoutbox) == 0


def test_recuperacion_limite_por_correo(usuario, mailoutbox):
    api = APIClient()

    for _ in range(2):
        r = api.post(
            URL_RECUPERAR,
            {"correo": usuario.correo},
            format="json"
        )

        assert r.status_code == 200

    assert len(mailoutbox) == 1


def test_restablecer_password_correctamente(usuario):
    api = APIClient()
    token = generar_token_recuperacion(usuario)

    r = api.post(
        URL_RESTABLECER,
        datos_restablecimiento(token),
        format="json"
    )

    usuario.refresh_from_db()

    assert r.status_code == 200
    assert usuario.check_password(NUEVA_CLAVE)
    assert not usuario.check_password("ClaveSegura123")

    assert RegistroAuditoria.objects.filter(
        accion="RESTABLECER_PASSWORD",
        entidad_id=usuario.pk
    ).exists()

    login = api.post(
        "/api/auth/login/",
        {
            "correo": usuario.correo,
            "password": NUEVA_CLAVE
        },
        format="json"
    )

    assert login.status_code == 200
    assert "access" in login.data


def test_restablecer_rechaza_token_reutilizado(usuario):
    api = APIClient()
    token = generar_token_recuperacion(usuario)
    datos = datos_restablecimiento(token)

    assert api.post(
        URL_RESTABLECER, datos, format="json"
    ).status_code == 200

    assert api.post(
        URL_RESTABLECER, datos, format="json"
    ).status_code == 400


def test_restablecer_password_no_coincide(usuario):
    api = APIClient()
    token = generar_token_recuperacion(usuario)
    datos = datos_restablecimiento(token)

    datos["confirmar_password"] = "OtraClave789"

    r = api.post(
        URL_RESTABLECER,
        datos,
        format="json"
    )

    assert r.status_code == 400

    usuario.refresh_from_db()
    assert usuario.check_password("ClaveSegura123")


def test_restablecer_password_debil(usuario):
    api = APIClient()
    token = generar_token_recuperacion(usuario)

    r = api.post(
        URL_RESTABLECER,
        {
            "token": token,
            "password": "12345678",
            "confirmar_password": "12345678"
        },
        format="json"
    )

    assert r.status_code == 400


def test_restablecer_token_vencido(usuario, settings):
    settings.RECUPERACION_PASSWORD_SEGUNDOS = -1

    api = APIClient()
    token = generar_token_recuperacion(usuario)

    r = api.post(
        URL_RESTABLECER,
        datos_restablecimiento(token),
        format="json"
    )

    assert r.status_code == 400


def test_restablecer_token_alterado(usuario):
    api = APIClient()
    token = generar_token_recuperacion(usuario)

    r = api.post(
        URL_RESTABLECER,
        datos_restablecimiento(token + "alterado"),
        format="json"
    )

    assert r.status_code == 400

def iniciar_sesion(api, usuario, password="ClaveSegura123"):
    r = api.post(
        "/api/auth/login/",
        {
            "correo": usuario.correo,
            "password": password
        },
        format="json"
    )

    assert r.status_code == 200

    return r.data


def cambiar_password(api, usuario):
    token = generar_token_recuperacion(usuario)

    r = api.post(
        URL_RESTABLECER,
        datos_restablecimiento(token),
        format="json"
    )

    assert r.status_code == 200


def test_refresh_valido_antes_de_cambiar_password(usuario):
    api = APIClient()
    tokens = iniciar_sesion(api, usuario)

    r = api.post(
        "/api/auth/refresh/",
        {"refresh": tokens["refresh"]},
        format="json"
    )

    assert r.status_code == 200
    assert "access" in r.data


def test_access_anterior_invalido_despues_de_recuperar(usuario):
    api = APIClient()
    tokens = iniciar_sesion(api, usuario)

    api.credentials(
        HTTP_AUTHORIZATION=f"Bearer {tokens['access']}"
    )

    assert api.get("/api/auth/me/").status_code == 200

    api.credentials()

    cambiar_password(api, usuario)

    api.credentials(
        HTTP_AUTHORIZATION=f"Bearer {tokens['access']}"
    )

    r = api.get("/api/auth/me/")

    assert r.status_code == 401


def test_refresh_anterior_invalido_despues_de_recuperar(usuario):
    api = APIClient()
    tokens = iniciar_sesion(api, usuario)

    cambiar_password(api, usuario)

    r = api.post(
        "/api/auth/refresh/",
        {"refresh": tokens["refresh"]},
        format="json"
    )

    assert r.status_code == 401


def test_nueva_sesion_valida_despues_de_recuperar(usuario):
    api = APIClient()

    cambiar_password(api, usuario)

    tokens = iniciar_sesion(
        api,
        usuario,
        NUEVA_CLAVE
    )

    api.credentials(
        HTTP_AUTHORIZATION=f"Bearer {tokens['access']}"
    )

    assert api.get("/api/auth/me/").status_code == 200

    api.credentials()

    r = api.post(
        "/api/auth/refresh/",
        {"refresh": tokens["refresh"]},
        format="json"
    )

    assert r.status_code == 200
    assert "access" in r.data