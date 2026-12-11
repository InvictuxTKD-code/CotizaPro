import { useState } from "react";
import { Link } from "react-router-dom";
import ChatWidget from "../components/ChatWidget.jsx";
import { BotonTema } from "../tema.jsx";
import { api, mensajesDeError } from "../api";
import { Campo, Errores } from "../components/ui.jsx";
import { formatearRut, rutValido } from "../util.js";

export default function Registro() {
  const [f, setF] = useState({
    tipo: "PARTICULAR",
    nombre: "",
    razon: "",
    rut: "",
    telefono: "",
    correo: "",
    password: "",
    acepta: false,
  });
  const [verClave, setVerClave] = useState(false);
  const [rutTocado, setRutTocado] = useState(false);
  const [errores, setErrores] = useState([]);
  const [cargando, setCargando] = useState(false);
  const [registrado, setRegistrado] = useState(false);

  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const empresa = f.tipo === "CONSTRUCTORA";
  const rutOk = rutValido(f.rut);

  const enviar = async (e) => {
    e.preventDefault();
    setErrores([]);
    if (!rutOk) {
      setRutTocado(true);
      setErrores(["Revisa el RUT: no es válido."]);
      return;
    }

    setCargando(true);
    try {
      await api.post("/auth/registro/", {
        tipo: f.tipo,
        nombre: f.nombre.trim(),
        nombre_razon_social: (empresa ? f.razon : f.nombre).trim(),
        rut: f.rut.trim(),
        telefono: f.telefono.trim(),
        correo: f.correo.trim(),
        password: f.password,
        acepta_tratamiento_datos: f.acepta,
      });
      setF((actual) => ({ ...actual, password: "" }));
      setRegistrado(true);
    } catch (err) {
      setErrores(mensajesDeError(err));
    } finally {
      setCargando(false);
    }
  };

  const Tipo = ({ valor, titulo, texto }) => (
    <label className={`opcion ${f.tipo === valor ? "sel" : ""}`}>
      <input
        type="radio"
        name="tipo"
        checked={f.tipo === valor}
        onChange={() => setF({ ...f, tipo: valor })}
      />
      <span>
        <strong>{titulo}</strong>
        <small>{texto}</small>
      </span>
    </label>
  );

  return (
    <div className="login-pagina">
      <BotonTema flotante />
      <ChatWidget />

      {registrado ? (
        <div className="tarjeta login ancho">
          <div className="marca-login">
            <img src="/logo.png" alt="M y C Pinturas" />
            <strong>CotizaPro</strong>
          </div>

          <h1>Verifica tu correo electrónico</h1>

          <div className="alerta info">Tu cuenta fue creada correctamente.</div>

          <p>Enviamos un enlace de verificación a:</p>

          <p className="centro">
            <strong>{f.correo}</strong>
          </p>

          <p>
            Revisa tu bandeja de entrada y sigue las instrucciones para activar
            tu cuenta.
          </p>

          <p>
            El enlace tiene una vigencia de una hora. Recuerda revisar también la
            carpeta de correo no deseado.
          </p>

          <Link className="btn" to="/login">
            Ir al inicio de sesión
          </Link>

          <p className="centro">
            ¿No recibiste el correo?{" "}
            <Link to="/reenviar-correo" state={{ correo: f.correo }}>
              Reenviar correo de verificación
            </Link>
          </p>
        </div>
      ) : (
        <form className="tarjeta login ancho registro" onSubmit={enviar}>
          <div className="marca-login">
            <img src="/logo.png" alt="M y C Pinturas" />
          </div>
          <h1>Crea tu cuenta</h1>
          <p className="suave sub">
            Es gratis y toma un minuto. Con tu cuenta podrás cotizar tu obra,
            descargar el presupuesto en PDF y seguir su estado.
          </p>

          <Errores lista={errores} />

          <fieldset>
            <legend>
              <span>1</span> ¿Quién va a cotizar?
            </legend>
            <div className="opciones">
              <Tipo
                valor="PARTICULAR"
                titulo="Persona"
                texto="Casa, departamento u otro proyecto personal"
              />
              <Tipo
                valor="CONSTRUCTORA"
                titulo="Empresa o constructora"
                texto="Cotizas a nombre de una empresa"
              />
            </div>
          </fieldset>

          <fieldset>
            <legend>
              <span>2</span> {empresa ? "Datos de la empresa" : "Tus datos"}
            </legend>
            {empresa ? (
              <>
                <Campo
                  etiqueta="Razón social"
                  ayuda="Es el nombre que aparecerá en tus presupuestos."
                >
                  <input
                    value={f.razon}
                    onChange={set("razon")}
                    placeholder="Ej: Constructora Los Ríos SpA"
                    required
                    autoComplete="organization"
                  />
                </Campo>
                <div className="fila">
                  <Campo
                    etiqueta="RUT de la empresa"
                    ayuda={
                      rutTocado && f.rut
                        ? rutOk
                          ? "✓ RUT válido"
                          : "✗ Revisa el RUT"
                        : "Con guion, ej: 76.123.456-7"
                    }
                  >
                    <input
                      value={f.rut}
                      onChange={set("rut")}
                      onBlur={() => {
                        setRutTocado(true);
                        setF((x) => ({ ...x, rut: formatearRut(x.rut) }));
                      }}
                      placeholder="76.123.456-7"
                      required
                      inputMode="text"
                      aria-invalid={rutTocado && !rutOk}
                    />
                  </Campo>
                  <Campo etiqueta="Tu nombre" ayuda="Persona de contacto.">
                    <input
                      value={f.nombre}
                      onChange={set("nombre")}
                      placeholder="Nombre y apellido"
                      required
                      autoComplete="name"
                    />
                  </Campo>
                </div>
              </>
            ) : (
              <div className="fila">
                <Campo
                  etiqueta="Nombre completo"
                  ayuda="Aparecerá en tus presupuestos."
                >
                  <input
                    value={f.nombre}
                    onChange={set("nombre")}
                    placeholder="Ej: Ana Soto Pérez"
                    required
                    autoComplete="name"
                  />
                </Campo>
                <Campo
                  etiqueta="RUT"
                  ayuda={
                    rutTocado && f.rut
                      ? rutOk
                        ? "✓ RUT válido"
                        : "✗ Revisa el RUT"
                      : "Con guion, ej: 12.345.678-5"
                  }
                >
                  <input
                    value={f.rut}
                    onChange={set("rut")}
                    onBlur={() => {
                      setRutTocado(true);
                      setF((x) => ({ ...x, rut: formatearRut(x.rut) }));
                    }}
                    placeholder="12.345.678-5"
                    required
                    aria-invalid={rutTocado && !rutOk}
                  />
                </Campo>
              </div>
            )}
            <Campo
              etiqueta="Teléfono (opcional)"
              ayuda="Para coordinar la medición de tu obra."
            >
              <input
                type="tel"
                value={f.telefono}
                onChange={set("telefono")}
                placeholder="+56 9 1234 5678"
                autoComplete="tel"
              />
            </Campo>
          </fieldset>

          <fieldset>
            <legend>
              <span>3</span> Datos de acceso
            </legend>
            <Campo
              etiqueta="Correo electrónico"
              ayuda="Lo usarás para iniciar sesión."
            >
              <input
                type="email"
                value={f.correo}
                onChange={set("correo")}
                placeholder="nombre@correo.cl"
                required
                autoComplete="email"
              />
            </Campo>
            <Campo
              etiqueta="Contraseña"
              ayuda="Mínimo 8 caracteres, y no solo números."
            >
              <span className="clave">
                <input
                  type={verClave ? "text" : "password"}
                  value={f.password}
                  onChange={set("password")}
                  minLength={8}
                  required
                  autoComplete="new-password"
                />
                <button
                  type="button"
                  className="btn sec peq"
                  onClick={() => setVerClave((v) => !v)}
                  aria-pressed={verClave}
                >
                  {verClave ? "Ocultar" : "Mostrar"}
                </button>
              </span>
            </Campo>
          </fieldset>

          <label className="check consentimiento">
            <input
              type="checkbox"
              checked={f.acepta}
              onChange={(e) => setF({ ...f, acepta: e.target.checked })}
              required
            />
            <span>
              Acepto que M y C Revestimientos y Pinturas SpA trate mis datos
              personales para gestionar mi cuenta y mis cotizaciones, según la{" "}
              <Link to="/privacidad" target="_blank" rel="noopener">
                Política de privacidad
              </Link>
              .
            </span>
          </label>

          <button className="btn" disabled={cargando || !f.acepta}>
            {cargando ? "Creando tu cuenta…" : "Crear cuenta"}
          </button>

          <p className="centro">
            ¿Ya tienes cuenta? <Link to="/login">Inicia sesión</Link> ·{" "}
            <Link to="/inicio">Volver al inicio</Link>
          </p>
        </form>
      )}
    </div>
  );
}