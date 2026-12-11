from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone

from apps.cotizaciones.models import (
    Cotizacion,
    DetalleCotizacion,
    HistorialEstado
)

from apps.chat.models import (
    ConversacionChat,
    EncuestaSatisfaccion
)

from apps.inventario.models import (
    Material,
    MovimientoInventario
)


PERIODOS = {30, 90, 365, 0}

MESES = [
    "ene", "feb", "mar", "abr",
    "may", "jun", "jul", "ago",
    "sep", "oct", "nov", "dic"
]


def _mes(d):
    return f"{d.year}-{d.month:02d}"


def _etiqueta(clave):
    a, m = clave.split("-")
    return f"{MESES[int(m) - 1]} {a[2:]}"


def _meses_entre(desde, hasta):
    y, m = desde.year, desde.month
    out = []

    while (y, m) <= (hasta.year, hasta.month):
        out.append(f"{y}-{m:02d}")

        y, m = (
            (y + 1, 1)
            if m == 12
            else (y, m + 1)
        )

    return out


def _pct(a, b):
    return round(a * 100 / b, 1) if b else None


def calcular_indicadores(
    dias=90,
    fecha_desde=None,
    fecha_hasta=None
):
    ahora = timezone.now()
    hoy = timezone.localdate(ahora)

    rango = (
        fecha_desde is not None
        and fecha_hasta is not None
    )

    desde = (
        ahora - timedelta(days=dias)
        if dias and not rango
        else None
    )

    def filtrar_periodo(qs, campo):
        if rango:
            return qs.filter(**{
                f"{campo}__date__gte": fecha_desde,
                f"{campo}__date__lte": fecha_hasta,
            })

        if desde:
            return qs.filter(**{
                f"{campo}__gte": desde
            })

        return qs

    cots = filtrar_periodo(
        Cotizacion.objects.all(),
        "fecha_solicitud"
    )

    por_estado = {
        e: 0 for e in Cotizacion.Estado.values
    }

    for fila in cots.values("estado").annotate(
        n=Count("id")
    ):
        por_estado[fila["estado"]] = fila["n"]

    total = sum(por_estado.values())

    decididas = (
        por_estado["APROBADA"]
        + por_estado["RECHAZADA"]
        + por_estado["ANULADA"]
    )

    mins = [
        (c - s).total_seconds() / 60
        for s, c in cots.exclude(
            fecha_calculo=None
        ).values_list(
            "fecha_solicitud",
            "fecha_calculo"
        )
    ]

    tiempo_prom = (
        round(sum(mins) / len(mins), 1)
        if mins else None
    )

    aprob = HistorialEstado.objects.filter(
        estado_nuevo="APROBADA",
        cotizacion__estado="APROBADA"
    )

    aprob = list(
        filtrar_periodo(
            aprob,
            "fecha"
        ).select_related("cotizacion")
    )

    ventas_neto = sum(
        (h.cotizacion.neto or 0)
        for h in aprob
    )

    if rango:
        inicio = fecha_desde
        fin = fecha_hasta

    else:
        primera = (
            Cotizacion.objects
            .order_by("fecha_solicitud")
            .values_list(
                "fecha_solicitud",
                flat=True
            )
            .first()
        )

        inicio = timezone.localdate(
            desde or primera or ahora
        )

        fin = hoy

    diaria = (
        rango
        and (fin - inicio).days < 31
    )

    def clave(fecha):
        local = timezone.localdate(fecha)

        return (
            local.isoformat()
            if diaria
            else _mes(local)
        )

    solicitudes = defaultdict(int)
    aprobadas = defaultdict(int)
    ventas = defaultdict(Decimal)

    for f in cots.values_list(
        "fecha_solicitud",
        flat=True
    ):
        solicitudes[clave(f)] += 1

    for h in aprob:
        aprobadas[clave(h.fecha)] += 1
        ventas[clave(h.fecha)] += (
            h.cotizacion.neto or 0
        )

    if diaria:
        claves = [
            (inicio + timedelta(days=i)).isoformat()
            for i in range(
                (fin - inicio).days + 1
            )
        ]

    else:
        claves = _meses_entre(inicio, fin)

        if not rango:
            claves = claves[-12:]

    serie = [
        {
            "mes": (
                f"{k[8:10]}/{k[5:7]}"
                if diaria
                else _etiqueta(k)
            ),
            "solicitudes": solicitudes[k],
            "aprobadas": aprobadas[k],
            "ventas": int(ventas[k]),
        }
        for k in claves
    ]

    ids = [
        h.cotizacion_id
        for h in aprob
    ]

    top = (
        DetalleCotizacion.objects
        .filter(cotizacion_id__in=ids)
        .values("tipo_acabado__nombre")
        .annotate(
            monto=Sum("costo_mano_obra"),
            cantidad=Sum("cantidad")
        )
        .order_by("-monto")[:6]
    )

    top_trabajos = [
        {
            "trabajo": t["tipo_acabado__nombre"],
            "monto": int(t["monto"] or 0),
            "cantidad": float(t["cantidad"] or 0)
        }
        for t in top
    ]

    bajo = [
        {
            "id": m.id,
            "nombre": m.nombre,
            "stock_actual": float(m.stock_actual),
            "stock_minimo": float(m.stock_minimo),
            "unidad": m.unidad
        }
        for m in Material.objects.filter(activo=True)
        if m.bajo_minimo
    ]

    mov = filtrar_periodo(
        MovimientoInventario.objects.filter(
            tipo="SALIDA",
            cotizacion__estado="APROBADA"
        ),
        "fecha"
    )

    consumo = [
        {
            "material": f["material__nombre"],
            "cantidad": float(f["c"]),
            "unidad": f["material__unidad"]
        }
        for f in mov.values(
            "material__nombre",
            "material__unidad"
        ).annotate(
            c=Sum("cantidad")
        ).order_by("-c")[:6]
    ]

    aprob_empresa = list(
        filtrar_periodo(
            HistorialEstado.objects.filter(
                estado_nuevo="APROBADA",
                cotizacion__origen_materiales="EMPRESA"
            ),
            "fecha"
        ).values_list(
            "cotizacion_id",
            flat=True
        ).distinct()
    )

    con_descuento = (
        MovimientoInventario.objects
        .filter(
            cotizacion_id__in=aprob_empresa,
            tipo="SALIDA"
        )
        .values("cotizacion_id")
        .distinct()
        .count()
    )

    convs = (
        ConversacionChat.objects
        .filter(mensajes__isnull=False)
        .distinct()
    )

    encuestas = EncuestaSatisfaccion.objects.all()

    convs = filtrar_periodo(
        convs,
        "fecha_inicio"
    )

    encuestas = filtrar_periodo(
        encuestas,
        "fecha"
    )

    n_conv = convs.count()

    n_res = convs.filter(
        resuelta_por_bot=True,
        derivada_a_humano=False
    ).count()

    punt = list(
        encuestas.values_list(
            "puntaje",
            flat=True
        )
    )

    chat = {
        "valor": _pct(n_res, n_conv),
        "casos": n_conv,
        "meta": "≥ 60 %"
    }

    satisf = {
        "valor": _pct(
            sum(1 for p in punt if p >= 4),
            len(punt)
        ),
        "casos": len(punt),
        "meta": "≥ 85 %"
    }

    return {
        "periodo_dias": (
            (fin - inicio).days + 1
            if rango
            else dias
        ),

        "fecha_desde": (
            inicio.isoformat()
            if rango
            else None
        ),

        "fecha_hasta": (
            fin.isoformat()
            if rango
            else None
        ),

        "agrupacion": (
            "dia" if diaria else "mes"
        ),

        "generado": ahora,

        "resumen": {
            "solicitudes": total,
            "por_estado": por_estado,
            "ventas_neto": int(ventas_neto),
            "aprobadas": len(aprob),

            "ticket_promedio": (
                int(ventas_neto / len(aprob))
                if aprob
                else None
            ),
        },

        "kpi": {
            "tiempo_cotizacion_min": {
                "valor": tiempo_prom,
                "casos": len(mins),
                "meta": "≤ 10 min"
            },

            "registradas": {
                "valor": total,
                "casos": total,
                "meta": "100 %"
            },

            "conversion": {
                "valor": _pct(
                    por_estado["APROBADA"],
                    decididas
                ),
                "casos": decididas,
                "meta": "≥ 60 %"
            },

            "inventario_automatico": {
                "valor": _pct(
                    con_descuento,
                    len(aprob_empresa)
                ),
                "casos": len(aprob_empresa),
                "meta": "100 %"
            },

            "chatbot": chat,
            "satisfaccion": satisf,
        },

        "serie": serie,
        "serie_mensual": serie,

        "top_trabajos": top_trabajos,

        "inventario": {
            "bajo_minimo": bajo,
            "consumo": consumo
        },
    }
