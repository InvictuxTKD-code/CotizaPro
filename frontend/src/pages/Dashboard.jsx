import { useEffect, useState } from "react";

import {
  ArcElement,
  BarElement,
  BarController,
  CategoryScale,
  Chart as ChartJS,
  DoughnutController,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip
} from "chart.js";

import { Bar, Doughnut } from "react-chartjs-2";
import { api, mensajesDeError } from "../api";
import { Errores } from "../components/ui.jsx";
import { useTema } from "../tema.jsx";
import { clp, fechaHora, num } from "../util.js";

ChartJS.register(
  ArcElement,
  BarElement,
  BarController,
  CategoryScale,
  DoughnutController,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip
);

function hoyChile() {
  const partes = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Santiago",
    year: "numeric",
    month: "2-digit",
    day: "2-digit"
  }).formatToParts(new Date());

  const valores = Object.fromEntries(
    partes.map(({ type, value }) => [type, value])
  );

  return `${valores.year}-${valores.month}-${valores.day}`;
}

function mostrarFecha(iso) {
  return iso.split("-").reverse().join("/");
}

function paleta(oscuro) {
  return oscuro
    ? {
        texto: "#c3cedd",
        grilla: "#2a3a51",
        azul: "#5a9be0",
        dorado: "#e0b84f",
        verde: "#5cd196",
        rojo: "#ff8f87",
        ambar: "#f0c35c"
      }
    : {
        texto: "#4a5666",
        grilla: "#e3e8ef",
        azul: "#1f5fa8",
        dorado: "#b98a1e",
        verde: "#1d7a4d",
        rojo: "#b3261e",
        ambar: "#c58a00"
      };
}

function Kpi({
  titulo,
  valor,
  sufijo = "",
  casos,
  meta,
  cumple,
  pendiente
}) {
  return (
    <div className="kpi">

      <span>{titulo}</span>

      {pendiente ? (
        <strong className="sin">Sin datos</strong>
      ) : (
        <strong>
          {valor === null || valor === undefined
            ? "—"
            : `${valor}${sufijo}`}
        </strong>
      )}

      {!pendiente && (
        <small>
          {casos} caso{casos === 1 ? "" : "s"} medido
          {casos === 1 ? "" : "s"}
        </small>
      )}

      <small
        className={`meta ${
          cumple === true
            ? "cumple"
            : cumple === false
              ? "no"
              : ""
        }`}
      >
        Meta: {meta}
      </small>

    </div>
  );
}

export default function Dashboard() {

  const { tema } = useTema();

  const c = paleta(tema === "dark");

  const hoy = hoyChile();

  const [desde, setDesde] = useState(hoyChile);
  const [hasta, setHasta] = useState(hoyChile);

  const [consulta, setConsulta] = useState(() => {
    const fecha = hoyChile();

    return {
      desde: fecha,
      hasta: fecha
    };
  });

  const [cargando, setCargando] = useState(true);
  const [d, setD] = useState(null);
  const [errores, setErrores] = useState([]);

  useEffect(() => {

    let vivo = true;

    setCargando(true);
    setD(null);
    setErrores([]);

    api.get("/dashboard/", {
      params: consulta
    })
      .then((r) => {
        if (vivo) setD(r.data);
      })
      .catch((e) => {
        if (vivo) {
          setErrores(mensajesDeError(e));
        }
      })
      .finally(() => {
        if (vivo) setCargando(false);
      });

    return () => {
      vivo = false;
    };

  }, [consulta]);

  const aplicar = (e) => {

    e.preventDefault();

    if (
      !desde ||
      !hasta ||
      desde > hasta ||
      hasta > hoy
    ) {
      setErrores([
        "Selecciona un rango de fechas válido, hasta hoy."
      ]);

      return;
    }

    setConsulta({ desde, hasta });
  };

  const verHoy = () => {

    const fecha = hoyChile();

    setDesde(fecha);
    setHasta(fecha);

    setConsulta({
      desde: fecha,
      hasta: fecha
    });
  };

  const base = {
    responsive: true,
    maintainAspectRatio: false,

    plugins: {
      legend: {
        labels: {
          color: c.texto
        }
      },
      tooltip: {
        callbacks: {}
      }
    },

    scales: {
      x: {
        ticks: { color: c.texto },
        grid: { color: c.grilla }
      },

      y: {
        ticks: {
          color: c.texto,
          precision: 0
        },
        grid: { color: c.grilla },
        beginAtZero: true
      }
    }
  };

  const k = d?.kpi;

  const serie = (
    d?.serie ??
    d?.serie_mensual ??
    []
  );

  const E = d?.resumen.por_estado;

  return (
    <>

      <div className="encabezado">
        <div>

          <h1>Dashboard gerencial</h1>

          <small>
            {d
              ? `Datos actualizados: ${fechaHora(d.generado)}`
              : cargando
                ? "Cargando…"
                : "Sin datos disponibles"}
          </small>

        </div>
      </div>

      <form
        className="tarjeta filtros"
        onSubmit={aplicar}
      >

        <label className="campo">
          <span>Desde</span>

          <input
            type="date"
            value={desde}
            max={hasta || hoy}
            required
            onChange={(e) =>
              setDesde(e.target.value)
            }
          />
        </label>

        <label className="campo">
          <span>Hasta</span>

          <input
            type="date"
            value={hasta}
            min={desde || undefined}
            max={hoy}
            required
            onChange={(e) =>
              setHasta(e.target.value)
            }
          />
        </label>

        <div className="acciones">

          <button
            className="btn"
            type="submit"
            disabled={cargando}
          >
            Consultar
          </button>

          <button
            className="btn sec"
            type="button"
            onClick={verHoy}
            disabled={cargando}
          >
            Hoy
          </button>

          <button
            className="btn sec"
            type="button"
            disabled={cargando}
            onClick={() =>
              setConsulta({ dias: 0 })
            }
          >
            Todo el historial
          </button>

        </div>

      </form>

      <Errores lista={errores} />

      {cargando && (
        <p className="suave" role="status">
          Consultando indicadores…
        </p>
      )}

      {d && (
        <p className="suave">

          Periodo consultado:{" "}

          {d.fecha_desde && d.fecha_hasta
            ? d.fecha_desde === d.fecha_hasta
              ? mostrarFecha(d.fecha_desde)
              : `${mostrarFecha(d.fecha_desde)} al ${mostrarFecha(d.fecha_hasta)}`
            : "Todo el historial"}

          {" "}· Hora de Chile

        </p>
      )}

      {d && (
        <>

          <div className="kpis">

            <div className="kpi">

              <span>Ventas aprobadas (neto)</span>

              <strong>
                {clp(d.resumen.ventas_neto)}
              </strong>

              <small>
                {d.resumen.aprobadas}{" "}

                {d.resumen.aprobadas === 1
                  ? "cotización aprobada"
                  : "cotizaciones aprobadas"}

                {d.resumen.ticket_promedio
                  ? ` · promedio ${clp(d.resumen.ticket_promedio)}`
                  : ""}
              </small>

            </div>

            <Kpi
              titulo="KPI-03 · Cotizaciones registradas"
              valor={k.registradas.valor}
              casos={k.registradas.casos}
              meta={k.registradas.meta}
            />

            <Kpi
              titulo="KPI-04 · Conversión a ventas"
              valor={k.conversion.valor}
              sufijo=" %"
              casos={k.conversion.casos}
              meta={k.conversion.meta}
              cumple={
                k.conversion.valor === null
                  ? undefined
                  : k.conversion.valor >= 60
              }
            />

            <Kpi
              titulo="KPI-01 · Tiempo de cotización"
              valor={k.tiempo_cotizacion_min.valor}
              sufijo=" min"
              casos={k.tiempo_cotizacion_min.casos}
              meta={k.tiempo_cotizacion_min.meta}
              cumple={
                k.tiempo_cotizacion_min.valor === null
                  ? undefined
                  : k.tiempo_cotizacion_min.valor <= 10
              }
            />

            <Kpi
              titulo="KPI-07 · Inventario automático"
              valor={k.inventario_automatico.valor}
              sufijo=" %"
              casos={k.inventario_automatico.casos}
              meta={k.inventario_automatico.meta}
              cumple={
                k.inventario_automatico.valor === null
                  ? undefined
                  : k.inventario_automatico.valor >= 100
              }
            />

            <Kpi
              titulo="KPI-05 · Consultas resueltas por chatbot"
              valor={k.chatbot.valor}
              sufijo=" %"
              casos={k.chatbot.casos}
              meta={k.chatbot.meta}
              cumple={
                k.chatbot.valor === null
                  ? undefined
                  : k.chatbot.valor >= 60
              }
            />

            <Kpi
              titulo="KPI-06 · Satisfacción del cliente"
              valor={k.satisfaccion.valor}
              sufijo=" %"
              casos={k.satisfaccion.casos}
              meta={k.satisfaccion.meta}
              cumple={
                k.satisfaccion.valor === null
                  ? undefined
                  : k.satisfaccion.valor >= 85
              }
            />

          </div>

          <div className="graficos">

            <div className="tarjeta">

              <h2>
                Solicitudes y ventas por{" "}
                {d.agrupacion === "dia"
                  ? "día"
                  : "mes"}
              </h2>

              <div className="caja-grafico">

                <Bar
                  data={{
                    labels: serie.map((s) => s.mes),

                    datasets: [
                      {
                        label: "Solicitudes",
                        data: serie.map(
                          (s) => s.solicitudes
                        ),
                        backgroundColor: c.azul,
                        yAxisID: "y",
                        borderRadius: 4
                      },
                      {
                        label: "Aprobadas",
                        data: serie.map(
                          (s) => s.aprobadas
                        ),
                        backgroundColor: c.verde,
                        yAxisID: "y",
                        borderRadius: 4
                      },
                      {
                        type: "line",
                        label: "Ventas netas ($)",
                        data: serie.map(
                          (s) => s.ventas
                        ),
                        borderColor: c.dorado,
                        backgroundColor: c.dorado,
                        yAxisID: "y1",
                        tension: 0
                      }
                    ]
                  }}

                  options={{
                    ...base,

                    scales: {
                      ...base.scales,

                      y1: {
                        position: "right",
                        beginAtZero: true,

                        grid: {
                          drawOnChartArea: false
                        },

                        ticks: {
                          color: c.texto,
                          callback: (v) => clp(v)
                        }
                      }
                    },

                    plugins: {
                      ...base.plugins,

                      tooltip: {
                        callbacks: {
                          label: (x) =>
                            x.dataset.yAxisID === "y1"
                              ? `Ventas: ${clp(x.parsed.y)}`
                              : `${x.dataset.label}: ${x.parsed.y}`
                        }
                      }
                    }
                  }}
                />

              </div>

            </div>

            <div className="tarjeta">

              <h2>Cotizaciones por estado</h2>

              <div className="caja-grafico">

                {d.resumen.solicitudes === 0 ? (

                  <p className="vacio">
                    Sin cotizaciones en el periodo.
                  </p>

                ) : (

                  <Doughnut

                    data={{
                      labels: [
                        "Pendientes",
                        "Aprobadas",
                        "Rechazadas",
                        "Anuladas"
                      ],

                      datasets: [{
                        data: [
                          E.PENDIENTE,
                          E.APROBADA,
                          E.RECHAZADA,
                          E.ANULADA ?? 0
                        ],

                        backgroundColor: [
                          c.ambar,
                          c.verde,
                          c.rojo,
                          "#94a3b8"
                        ],

                        borderColor:
                          tema === "dark"
                            ? "#162131"
                            : "#fff",

                        borderWidth: 2
                      }]
                    }}

                    options={{
                      responsive: true,
                      maintainAspectRatio: false,
                      cutout: "62%",

                      plugins: {
                        legend: {
                          position: "bottom",

                          labels: {
                            color: c.texto
                          }
                        }
                      }
                    }}
                  />

                )}

              </div>

            </div>

          </div>

          <div className="graficos">

            <div className="tarjeta">

              <h2>
                Trabajos más vendidos{" "}
                <small>
                  (monto neto, cotizaciones aprobadas)
                </small>
              </h2>

              <div className="caja-grafico">

                {d.top_trabajos.length === 0 ? (

                  <p className="vacio">
                    Aún no hay ventas aprobadas
                    en el periodo.
                  </p>

                ) : (

                  <Bar
                    data={{
                      labels: d.top_trabajos.map(
                        (t) => t.trabajo
                      ),

                      datasets: [{
                        label: "Monto neto",

                        data: d.top_trabajos.map(
                          (t) => t.monto
                        ),

                        backgroundColor: c.dorado,
                        borderRadius: 4
                      }]
                    }}

                    options={{
                      ...base,
                      indexAxis: "y",

                      plugins: {
                        legend: {
                          display: false
                        },

                        tooltip: {
                          callbacks: {
                            label: (x) =>
                              clp(x.parsed.x)
                          }
                        }
                      },

                      scales: {
                        x: {
                          beginAtZero: true,

                          ticks: {
                            color: c.texto,
                            callback: (v) => clp(v)
                          },

                          grid: {
                            color: c.grilla
                          }
                        },

                        y: {
                          ticks: {
                            color: c.texto
                          },

                          grid: {
                            display: false
                          }
                        }
                      }
                    }}
                  />

                )}

              </div>

            </div>

            <div className="tarjeta">

              <h2>
                Materiales descontados{" "}
                <small>
                  (aprobaciones vigentes)
                </small>
              </h2>

              <div className="caja-grafico">

                {d.inventario.consumo.length === 0 ? (

                  <p className="vacio">
                    Sin descuentos asociados a
                    aprobaciones vigentes en el periodo.
                  </p>

                ) : (

                  <Bar
                    data={{
                      labels: d.inventario.consumo.map(
                        (m) => m.material
                      ),

                      datasets: [{
                        label: "Cantidad",

                        data: d.inventario.consumo.map(
                          (m) => m.cantidad
                        ),

                        backgroundColor: c.azul,
                        borderRadius: 4
                      }]
                    }}

                    options={{
                      ...base,
                      indexAxis: "y",

                      plugins: {
                        legend: {
                          display: false
                        }
                      },

                      scales: {
                        x: {
                          beginAtZero: true,

                          ticks: {
                            color: c.texto
                          },

                          grid: {
                            color: c.grilla
                          }
                        },

                        y: {
                          ticks: {
                            color: c.texto
                          },

                          grid: {
                            display: false
                          }
                        }
                      }
                    }}
                  />

                )}

              </div>

            </div>

          </div>

          <h2>
            Materiales que requieren reposición{" "}
            <small>(stock actual)</small>
          </h2>

          <div className="tarjeta sin-padding">

            <div className="tabla-wrap">

              <table>

                <thead>
                  <tr>
                    <th>Material</th>

                    <th className="der">
                      Stock actual
                    </th>

                    <th className="der">
                      Mínimo
                    </th>
                  </tr>
                </thead>

                <tbody>

                  {d.inventario.bajo_minimo.length === 0 && (
                    <tr>
                      <td colSpan={3} className="vacio">
                        Todo el inventario está
                        sobre el mínimo.
                      </td>
                    </tr>
                  )}

                  {d.inventario.bajo_minimo.map((m) => (

                    <tr key={m.id}>

                      <td>
                        <strong>{m.nombre}</strong>
                      </td>

                      <td className="der">
                        {num(m.stock_actual)} {m.unidad}
                      </td>

                      <td className="der">
                        {num(m.stock_minimo)}
                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

          </div>

          <p
            className="nota"
            style={{ marginTop: ".8rem" }}
          >
            Las solicitudes se filtran por su fecha
            de registro y las ventas por su fecha de
            aprobación. Se muestra el estado actual
            de las cotizaciones. Las alertas de
            reposición reflejan el stock actual.
            Con pocos casos, interpreta los
            porcentajes junto a su muestra.
          </p>

        </>
      )}

    </>
  );
}
