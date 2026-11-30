import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { BotonTema } from "../tema.jsx";
import { api, mensajesDeError } from "../api";
import { Errores } from "../components/ui.jsx";

export default function VerificarCorreo() {
  const [parametros, setParametros] = useSearchParams();
  const token = parametros.get("token");

  const [estado, setEstado] = useState("pendiente");
  const [errores, setErrores] = useState([]);

  const verificar = async () => {
    if (!token || estado === "cargando") return;

    setEstado("cargando");
    setErrores([]);

    try {
      await api.post("/auth/verificar-correo/", {
        token: token
      });

      setEstado("exito");
      setParametros({}, { replace: true });

    } catch (err) {
      setErrores(mensajesDeError(err));
      setEstado("error");
    }
  };

  return (
    <div className="login-pagina">
      <BotonTema flotante />

      <div className="tarjeta login ancho">
        <div className="marca-login">
          <img src="/logo.png" alt="M y C Pinturas" />
          <strong>CotizaPro</strong>
          <small>M y C Revestimientos y Pinturas SpA</small>
        </div>

        <h1>Verificación de correo</h1>

        {estado === "exito" ? (
          <>
            <div className="alerta info">
              Tu correo electrónico fue verificado
              correctamente.
            </div>

            <p>
              Tu cuenta está habilitada. Ya puedes iniciar
              sesión y solicitar cotizaciones.
            </p>

            <Link className="btn" to="/login">
              Iniciar sesión
            </Link>
          </>
        ) : !token ? (
          <>
            <div className="alerta error">
              No se encontró un enlace de verificación válido.
            </div>

            <Link className="btn" to="/login">
              Volver al inicio
            </Link>
            <p className="centro">
              <Link to="/reenviar-correo">
                Solicitar un nuevo enlace
              </Link>
            </p>
          </>
        ) : (
          <>
            <Errores lista={errores} />
            {estado === "error" && (
                <p className="centro">
                    ¿Tu enlace ha expirado?{" "}
                    <Link to="/reenviar-correo">
                    Solicitar un nuevo enlace
                    </Link>
                </p>
                )}

            <p>
              Confirma tu correo electrónico para habilitar
              el acceso a CotizaPro.
            </p>

            <button
              className="btn"
              onClick={verificar}
              disabled={estado === "cargando"}
            >
              {estado === "cargando"
                ? "Verificando…"
                : "Verificar mi correo"}
            </button>

            <p className="centro">
              <Link to="/login">
                Volver al inicio de sesión
              </Link>
            </p>
          </>
        )}
      </div>
    </div>
  );
}