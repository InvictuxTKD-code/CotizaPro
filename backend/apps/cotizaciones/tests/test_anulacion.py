import pytest

from django.core.cache import cache
from rest_framework.test import APIClient

from apps.auditoria.models import RegistroAuditoria
from apps.clientes.models import Cliente
from apps.cotizaciones.models import (
    Cotizacion,
    TipoAcabado,
    HistorialEstado,
)
from apps.cotizaciones.servicio import anular
from apps.inventario.models import (
    Material,
    MovimientoInventario,
)
from apps.usuarios.models import Usuario, Rol


pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def administrador():
    return Usuario.objects.create_user(
        correo="admin@ejemplo.cl",
        password="ClaveSegura123",
        nombre="Administrador",
        rol=Rol.ADMINISTRADOR,
    )


@pytest.fixture
def admin_api(administrador):
    api = APIClient()
    api.force_authenticate(user=administrador)
    return api


@pytest.fixture
def cliente():
    usuario = Usuario.objects.create_user(
        correo="cliente@ejemplo.cl",
        password="ClaveSegura123",
        nombre="Cliente",
        rol=Rol.CLIENTE,
    )

    return Cliente.objects.create(
        usuario=usuario,
        tipo="PARTICULAR",
        nombre_razon_social="Cliente de prueba",
        rut="11111111-1",
        correo_contacto=usuario.correo,
    )


@pytest.fixture
def catalogo():
    pintura = Material.objects.create(
        nombre="Pintura látex",
        categoria="Pintura",
        unidad="galón",
        precio_unitario=20000,
        stock_actual=50,
    )

    Material.objects.create(
        nombre="Rodillo",
        categoria="Rodillo",
        unidad="unidad",
        precio_unitario=3000,
        stock_actual=50,
    )

    Material.objects.create(
        nombre="Brocha",
        categoria="Brocha",
        unidad="unidad",
        precio_unitario=2000,
        stock_actual=50,
    )

    return TipoAcabado.objects.create(
        nombre="Pintura látex",
        unidad="M2",
        precio_unitario=4500,
        precio_mano_obra=2500,
        material=pintura,
        rendimiento_m2=34,
        manos_recomendadas=2,
    )


def crear_cotizacion(
    api, cliente, catalogo, origen="EMPRESA"
):
    r = api.post(
        "/api/cotizaciones/",
        {
            "cliente": cliente.pk,
            "nombre_obra": "Casa de prueba",
            "direccion_obra": "Calle de prueba",
            "ciudad": "Valdivia",
            "origen_materiales": origen,
            "num_pintores": 2,
            "semanas_obra": 2,
            "detalles": [
                {
                    "descripcion": "Muros",
                    "textura": "NORMAL",
                    "cantidad": "100",
                    "tipo_acabado": catalogo.pk,
                }
            ]
        },
        format="json"
    )

    assert r.status_code == 201

    return Cotizacion.objects.get(pk=r.data["id"])


def aprobar_cotizacion(api, cotizacion):
    r = api.post(
        f"/api/cotizaciones/{cotizacion.pk}/aprobar/"
    )

    assert r.status_code == 200

    cotizacion.refresh_from_db()


def anular_cotizacion(
    api, cotizacion, motivo="Cliente cancela proyecto"
):
    return api.post(
        f"/api/cotizaciones/{cotizacion.pk}/anular/",
        {"motivo": motivo},
        format="json"
    )


def stock_actual():
    return dict(
        Material.objects.values_list(
            "pk", "stock_actual"
        )
    )


@pytest.fixture
def aprobada(admin_api, cliente, catalogo):
    cotizacion = crear_cotizacion(
        admin_api, cliente, catalogo
    )

    aprobar_cotizacion(admin_api, cotizacion)

    return cotizacion


def test_anular_devuelve_stock(
    admin_api, cliente, catalogo
):
    stock_inicial = stock_actual()

    cotizacion = crear_cotizacion(
        admin_api, cliente, catalogo
    )

    aprobar_cotizacion(admin_api, cotizacion)

    assert stock_actual() != stock_inicial

    r = anular_cotizacion(admin_api, cotizacion)

    assert r.status_code == 200
    assert r.data["estado"] == "ANULADA"
    assert stock_actual() == stock_inicial

    cotizacion.refresh_from_db()

    assert cotizacion.fecha_anulacion is not None
    assert cotizacion.motivo_anulacion


def test_anulacion_registra_movimientos_e_historial(
    admin_api, aprobada
):
    salidas = dict(
        MovimientoInventario.objects.filter(
            cotizacion=aprobada,
            tipo="SALIDA"
        ).values_list("material_id", "cantidad")
    )

    r = anular_cotizacion(admin_api, aprobada)

    assert r.status_code == 200

    entradas = dict(
        MovimientoInventario.objects.filter(
            cotizacion=aprobada,
            tipo="ENTRADA"
        ).values_list("material_id", "cantidad")
    )

    assert entradas == salidas
    assert len(entradas) == 3

    assert HistorialEstado.objects.filter(
        cotizacion=aprobada,
        estado_anterior="APROBADA",
        estado_nuevo="ANULADA"
    ).exists()

    assert RegistroAuditoria.objects.filter(
        accion="ANULAR_COTIZACION",
        entidad_id=aprobada.pk
    ).exists()


def test_no_permite_doble_anulacion(
    admin_api, aprobada
):
    assert anular_cotizacion(
        admin_api, aprobada
    ).status_code == 200

    stock_devuelto = stock_actual()

    assert anular_cotizacion(
        admin_api, aprobada
    ).status_code == 400

    assert stock_actual() == stock_devuelto


def test_no_anula_cotizacion_pendiente(
    admin_api, cliente, catalogo
):
    cotizacion = crear_cotizacion(
        admin_api, cliente, catalogo
    )

    stock_inicial = stock_actual()

    r = anular_cotizacion(admin_api, cotizacion)

    assert r.status_code == 400

    cotizacion.refresh_from_db()

    assert cotizacion.estado == "PENDIENTE"
    assert stock_actual() == stock_inicial


def test_no_anula_cotizacion_rechazada(
    admin_api, cliente, catalogo
):
    cotizacion = crear_cotizacion(
        admin_api, cliente, catalogo
    )

    r = admin_api.post(
        f"/api/cotizaciones/{cotizacion.pk}/rechazar/",
        {"motivo": "Proyecto rechazado"},
        format="json"
    )

    assert r.status_code == 200

    assert anular_cotizacion(
        admin_api, cotizacion
    ).status_code == 400


def test_anulacion_exige_motivo(
    admin_api, aprobada
):
    stock_anterior = stock_actual()

    r = anular_cotizacion(
        admin_api, aprobada, "   "
    )

    assert r.status_code == 400

    aprobada.refresh_from_db()

    assert aprobada.estado == "APROBADA"
    assert stock_actual() == stock_anterior


def test_cliente_no_puede_anular(
    cliente, aprobada
):
    api = APIClient()
    api.force_authenticate(user=cliente.usuario)

    r = anular_cotizacion(api, aprobada)

    assert r.status_code == 403


def test_supervisor_no_puede_anular(aprobada):
    supervisor = Usuario.objects.create_user(
        correo="supervisor@ejemplo.cl",
        password="ClaveSegura123",
        nombre="Supervisor",
        rol=Rol.EJECUTIVO,
    )

    api = APIClient()
    api.force_authenticate(user=supervisor)

    r = anular_cotizacion(api, aprobada)

    assert r.status_code == 403


def test_materiales_del_cliente_no_modifican_stock(
    admin_api, cliente, catalogo
):
    stock_inicial = stock_actual()

    cotizacion = crear_cotizacion(
        admin_api,
        cliente,
        catalogo,
        origen="CLIENTE"
    )

    aprobar_cotizacion(admin_api, cotizacion)

    r = anular_cotizacion(admin_api, cotizacion)

    assert r.status_code == 200
    assert stock_actual() == stock_inicial

    assert not MovimientoInventario.objects.filter(
        cotizacion=cotizacion
    ).exists()


def test_devuelve_cantidades_originales(
    admin_api, cliente, catalogo
):
    stock_inicial = stock_actual()

    cotizacion = crear_cotizacion(
        admin_api, cliente, catalogo
    )

    aprobar_cotizacion(admin_api, cotizacion)

    cotizacion.detalles.update(
        cantidad_material=20
    )

    cotizacion.insumos.update(
        cantidad=15
    )

    r = anular_cotizacion(admin_api, cotizacion)

    assert r.status_code == 200
    assert stock_actual() == stock_inicial


def test_fallo_revierte_toda_la_anulacion(
    administrador, aprobada, monkeypatch
):
    from apps.inventario import servicio

    stock_anterior = stock_actual()

    mover_original = servicio.mover_stock
    llamadas = 0

    def movimiento_con_fallo(*args, **kwargs):
        nonlocal llamadas

        llamadas += 1

        if llamadas == 2:
            raise RuntimeError("Fallo simulado")

        return mover_original(*args, **kwargs)

    monkeypatch.setattr(
        servicio,
        "mover_stock",
        movimiento_con_fallo
    )

    with pytest.raises(RuntimeError):
        anular(
            aprobada,
            administrador,
            "Prueba de reversión"
        )

    aprobada.refresh_from_db()

    assert aprobada.estado == "APROBADA"
    assert aprobada.fecha_anulacion is None
    assert stock_actual() == stock_anterior

    assert not MovimientoInventario.objects.filter(
        cotizacion=aprobada,
        tipo="ENTRADA"
    ).exists()

    assert not HistorialEstado.objects.filter(
        cotizacion=aprobada,
        estado_nuevo="ANULADA"
    ).exists()

    assert not RegistroAuditoria.objects.filter(
        accion="ANULAR_COTIZACION",
        entidad_id=aprobada.pk
    ).exists()