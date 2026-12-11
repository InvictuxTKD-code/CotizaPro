from datetime import datetime, time, timedelta

import pytest

from django.utils import timezone

from apps.cotizaciones.models import Cotizacion

from apps.inventario.tests.test_aprobacion import (
    mundo,
    pedir
)


pytestmark = pytest.mark.django_db


def consultar(mundo, desde, hasta):
    return mundo["adm"].get(
        "/api/dashboard/",
        {
            "desde": desde.isoformat(),
            "hasta": hasta.isoformat()
        }
    )


def test_dia_incluye_ambos_extremos_en_hora_chile(mundo):

    dia = timezone.localdate() - timedelta(days=2)

    fechas = (
        (dia, time.min),
        (dia, time.max),
        (dia - timedelta(days=1), time.max),
        (dia + timedelta(days=1), time.min)
    )

    for fecha, hora in fechas:

        cid = pedir(
            mundo,
            origen="CLIENTE"
        )

        instante = timezone.make_aware(
            datetime.combine(fecha, hora)
        )

        Cotizacion.objects.filter(
            pk=cid
        ).update(
            fecha_solicitud=instante,
            fecha_calculo=instante
        )

    r = consultar(mundo, dia, dia)

    assert r.status_code == 200
    assert r.data["resumen"]["solicitudes"] == 2
    assert r.data["agrupacion"] == "dia"
    assert len(r.data["serie"]) == 1
    assert r.data["serie"][0]["solicitudes"] == 2


def test_rango_diario_incluye_dias_sin_datos(mundo):

    fin = timezone.localdate() - timedelta(days=1)

    inicio = fin - timedelta(days=2)

    r = consultar(mundo, inicio, fin)

    assert r.status_code == 200

    assert len(r.data["serie"]) == 3

    assert all(
        x["solicitudes"] == 0
        for x in r.data["serie"]
    )


def test_rango_largo_agrupa_por_mes(mundo):

    fin = timezone.localdate()

    inicio = fin - timedelta(days=90)

    r = consultar(mundo, inicio, fin)

    assert r.status_code == 200
    assert r.data["agrupacion"] == "mes"
    assert 3 <= len(r.data["serie"]) <= 4


def test_rechaza_rangos_invalidos(mundo):

    hoy = timezone.localdate()

    assert consultar(
        mundo,
        hoy,
        hoy - timedelta(days=1)
    ).status_code == 400

    assert consultar(
        mundo,
        hoy,
        hoy + timedelta(days=1)
    ).status_code == 400

    assert mundo["adm"].get(
        "/api/dashboard/?desde=2026-01-01"
    ).status_code == 400

    assert mundo["adm"].get(
        "/api/dashboard/?desde=abc&hasta=abc"
    ).status_code == 400


def test_anulada_no_cuenta_como_venta_ni_consumo(mundo):

    cid = pedir(
        mundo,
        num_pintores=2,
        semanas_obra=2
    )

    assert mundo["adm"].post(
        f"/api/cotizaciones/{cid}/aprobar/"
    ).status_code == 200

    assert mundo["adm"].post(
        f"/api/cotizaciones/{cid}/anular/",
        {"motivo": "Prueba"},
        format="json"
    ).status_code == 200

    r = consultar(
        mundo,
        timezone.localdate() - timedelta(days=1),
        timezone.localdate()
    )

    assert r.status_code == 200

    d = r.data

    assert d["resumen"]["por_estado"]["ANULADA"] == 1

    assert d["resumen"]["ventas_neto"] == 0

    assert d["kpi"]["conversion"]["valor"] == 0

    assert d["kpi"]["inventario_automatico"]["valor"] == 100

    assert d["inventario"]["consumo"] == []