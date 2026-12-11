import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { BotonTema } from "../tema.jsx";
import { api, mensajesDeError } from "../api";
import { Campo, Errores } from "../components/ui.jsx";

export default function RecuperarPassword() {
  const location = useLocation();

  const [correo, setCorreo] = useState(
    location.state?.correo || ""
  );

  const [errores, setErrores] = useState([]);
  const [mensaje, setMensaje] = useState("");
  const [cargando, setCargando] = useState(false);

  const enviar = async (e) => {
    e.preventDefault();
    setErrores([]);
    setMensaje("");
    setCargando(true);

    try {
      const respuesta = await api.post(
        "/auth/recuperar-password/",
        { correo: correo.trim() }
      );

      setMensaje(respuesta.data.detalle);
    } catch (err) {
      if (err.response?.status === 429) {
        setErrores([
          "Has realizado demasiadas solicitudes. Intenta nuevamente en unos minutos."
        ]);
      } else {
        setErrores(mensajesDeError(err));
      }
    } finally {
      setCargando(false);
    }
  };

  return (
    <div className="login-pagina">
      <BotonTema flotante />

      <form
        className="tarjeta login ancho"
        onSubmit={enviar}
      >
        <div className="marca-login">
          <img src="/logo.png" alt="M y C Pinturas" />
          <strong>CotizaPro</strong>
          <small>
            M y C Revestimientos y Pinturas SpA
          </small>
        </div>

        <h1>Recuperar contraseña</h1>

        <p>
          Ingresa el correo electrónico asociado a tu
          cuenta para solicitar un enlace de recuperación.
        </p>

        <Errores lista={errores} />

        {mensaje && (
          <div className="alerta info" role="status">
            {mensaje}

            <p>
              Revisa tu bandeja de entrada y la carpeta
              de correo no deseado.
            </p>
          </div>
        )}

        <Campo etiqueta="Correo electrónico">
          <input
            type="email"
            value={correo}
            onChange={(e) => setCorreo(e.target.value)}
            autoComplete="email"
            required
          />
        </Campo>

        <button className="btn" disabled={cargando}>
          {cargando
            ? "Enviando..."
            : "Enviar enlace de recuperación"}
        </button>

        <p className="centro">
          <Link to="/login">
            Volver al inicio de sesión
          </Link>
        </p>
      </form>
    </div>
  );
}