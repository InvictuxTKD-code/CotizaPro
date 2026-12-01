import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { BotonTema } from "../tema.jsx";
import { api, mensajesDeError } from "../api";
import { useAuth } from "../auth.jsx";
import { Campo, Errores } from "../components/ui.jsx";

export default function RestablecerPassword() {
  const [parametros, setParametros] = useSearchParams();
  const token = parametros.get("token");

  const { salir } = useAuth();

  const [password, setPassword] = useState("");
  const [confirmar, setConfirmar] = useState("");
  const [mostrar, setMostrar] = useState(false);
  const [errores, setErrores] = useState([]);
  const [cargando, setCargando] = useState(false);
  const [exito, setExito] = useState(false);

  const enviar = async (e) => {
    e.preventDefault();
    setErrores([]);

    if (!token) {
      setErrores([
        "No se encontró un enlace de recuperación válido."
      ]);
      return;
    }

    if (password !== confirmar) {
      setErrores([
        "Las contraseñas no coinciden."
      ]);
      return;
    }

    setCargando(true);

    try {
      await api.post(
        "/auth/restablecer-password/",
        {
          token: token,
          password: password,
          confirmar_password: confirmar
        }
      );

      setPassword("");
      setConfirmar("");
      setExito(true);
      setParametros({}, { replace: true });

      salir();

    } catch (err) {
      setErrores(mensajesDeError(err));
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

        <h1>Restablecer contraseña</h1>

        {exito ? (
          <>
            <div className="alerta info" role="status">
              Tu contraseña fue actualizada correctamente.
            </div>

            <p>
              Las sesiones anteriores han perdido
              su validez. Ya puedes iniciar sesión
              utilizando tu nueva contraseña.
            </p>

            <Link className="btn" to="/login">
              Iniciar sesión
            </Link>
          </>
        ) : !token ? (
          <>
            <div className="alerta error">
              El enlace de recuperación no es válido.
            </div>

            <Link
              className="btn"
              to="/recuperar-password"
            >
              Solicitar un nuevo enlace
            </Link>
          </>
        ) : (
          <>
            <p>
              Ingresa una nueva contraseña para
              acceder de forma segura a tu cuenta.
            </p>

            <Errores lista={errores} />

            <Campo
              etiqueta="Nueva contraseña"
              ayuda="Mínimo 8 caracteres. Evita contraseñas comunes."
            >
              <input
                type={mostrar ? "text" : "password"}
                value={password}
                onChange={(e) =>
                  setPassword(e.target.value)
                }
                autoComplete="new-password"
                minLength={8}
                maxLength={128}
                required
              />
            </Campo>

            <Campo etiqueta="Confirmar contraseña">
              <input
                type={mostrar ? "text" : "password"}
                value={confirmar}
                onChange={(e) =>
                  setConfirmar(e.target.value)
                }
                autoComplete="new-password"
                minLength={8}
                maxLength={128}
                required
              />
            </Campo>

            <label>
              <input
                type="checkbox"
                checked={mostrar}
                onChange={(e) =>
                  setMostrar(e.target.checked)
                }
              />
              {" "}Mostrar contraseñas
            </label>

            <button
              className="btn"
              disabled={cargando}
            >
              {cargando
                ? "Actualizando..."
                : "Cambiar contraseña"}
            </button>

            <p className="centro">
              ¿Tu enlace ha expirado?{" "}
              <Link to="/recuperar-password">
                Solicitar otro enlace
              </Link>
            </p>

            <p className="centro">
              <Link to="/login">
                Volver al inicio de sesión
              </Link>
            </p>
          </>
        )}
      </form>
    </div>
  );
}