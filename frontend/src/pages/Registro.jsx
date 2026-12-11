import ChatWidget from "../components/ChatWidget.jsx";
import { BotonTema } from "../tema.jsx";
import { useState } from "react";
import { Link } from "react-router-dom";
import { api, mensajesDeError } from "../api";
import { useAuth } from "../auth.jsx";
import { Campo, Errores } from "../components/ui.jsx";
import { formatearRut, rutValido } from "../util.js";

export default function Registro() {
  const nav = useNavigate();
  const { entrar } = useAuth();
  const [f, setF] = useState({ tipo: "PARTICULAR", nombre: "", razon: "", rut: "", telefono: "", correo: "", password: "", acepta: false });
  const [verClave, setVerClave] = useState(false);
  const [rutTocado, setRutTocado] = useState(false);
  const [errores, setErrores] = useState([]);
  const [cargando, setCargando] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const empresa = f.tipo === "CONSTRUCTORA";
  const rutOk = rutValido(f.rut);

  const enviar = async (e) => {
    e.preventDefault();
    setErrores([]);
    if (!rutOk) { setRutTocado(true); setErrores(["Revisa el RUT: no es válido."]); return; }
    setCargando(true);

    try {
      await api.post("/auth/registro/", {
        tipo: f.tipo, nombre: f.nombre.trim(), nombre_razon_social: (empresa ? f.razon : f.nombre).trim(),
        rut: f.rut, telefono: f.telefono.trim(), correo: f.correo.trim(), password: f.password, acepta_tratamiento_datos: f.acepta,
      });
      await entrar(f.correo.trim(), f.password);
      nav("/nueva");
    } catch (err) { setErrores(mensajesDeError(err)); }
    finally { setCargando(false); }
  };

  const Tipo = ({ valor, titulo, texto }) => (
    <label className={`opcion ${f.tipo === valor ? "sel" : ""}`}>
      <input type="radio" name="tipo" checked={f.tipo === valor} onChange={() => setF({ ...f, tipo: valor })} />
      <span><strong>{titulo}</strong><small>{texto}</small></span>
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

          <div className="alerta info">
            Tu cuenta fue creada correctamente.
          </div>

          <p>
            Enviamos un enlace de verificación a:
          </p>

          <p className="centro">
            <strong>{f.correo}</strong>
          </p>

          <p>
            Revisa tu bandeja de entrada y sigue las
            instrucciones para activar tu cuenta.
          </p>

          <p>
            El enlace tiene una vigencia de una hora.
            Recuerda revisar también la carpeta de
            correo no deseado.
          </p>

          <Link className="btn" to="/login">
            Ir al inicio de sesión
          </Link>

          <p className="centro">
            ¿No recibiste el correo?{" "}
            <Link
              to="/reenviar-correo"
              state={{ correo: f.correo }}
            >
              Reenviar correo de verificación
            </Link>
          </p>
        </div>
      ) : (
        <form
          className="tarjeta login ancho"
          onSubmit={enviar}
        >
          <h1>Crear cuenta de cliente</h1>

          <Errores lista={errores} />

          <Campo etiqueta="Tipo de cliente">
            <select value={f.tipo} onChange={set("tipo")}>
              <option value="PARTICULAR">
                Particular
              </option>
              <option value="CONSTRUCTORA">
                Constructora / empresa
              </option>
            </select>
          </Campo>

          <div className="fila">
            <Campo etiqueta="Tu nombre">
              <input
                value={f.nombre}
                onChange={set("nombre")}
                required
              />
            </Campo>

            <Campo
              etiqueta={
                f.tipo === "CONSTRUCTORA"
                  ? "Razón social"
                  : "Nombre para la cotización"
              }
            >
              <input
                value={f.nombre_razon_social}
                onChange={set("nombre_razon_social")}
                required
              />
            </Campo>
          </div>

          <div className="fila">
            <Campo etiqueta="RUT">
              <input
                value={f.rut}
                onChange={set("rut")}
                required
                placeholder="Ej: 12.345.678-5"
              />
            </Campo>

            <Campo etiqueta="Teléfono">
              <input
                value={f.telefono}
                onChange={set("telefono")}
              />
            </Campo>
          </div>

          <Campo etiqueta="Correo">
            <input
              type="email"
              value={f.correo}
              onChange={set("correo")}
              required
            />
          </Campo>

          <Campo
            etiqueta="Contraseña"
            ayuda="Mínimo 8 caracteres, no solo números."
          >
            <input
              type="password"
              value={f.password}
              onChange={set("password")}
              minLength={8}
              required
              autoComplete="new-password"
            />
          </Campo>

          <button className="btn" disabled={cargando}>
            {cargando ? "Creando…" : "Crear cuenta"}
          </button>

          <p className="centro">
            <Link to="/login">Ya tengo cuenta</Link>
          </p>
        </form>
      )}
    </div>
  );
}
