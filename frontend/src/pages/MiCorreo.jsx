import { useEffect, useState } from "react";
import { api, mensajesDeError } from "../api";
import { Campo, Errores } from "../components/ui.jsx";

export default function MiCorreo() {
  const [perfil, setPerfil] = useState(null);
  const [password, setPassword] = useState("");
  const [errores, setErrores] = useState([]);
  const [mensaje, setMensaje] = useState("");
  const [cargando, setCargando] = useState(false);

  const cargarPerfil = async () => {
    setErrores([]);

    try {
      const { data } = await api.get("/auth/me/");
      setPerfil(data);
    } catch (err) {
      setErrores(mensajesDeError(err));
    }
  };

  useEffect(() => {
    cargarPerfil();
  }, []);

  const enviar = async (e) => {
    e.preventDefault();

    setErrores([]);
    setMensaje("");
    setCargando(true);

    try {
      const { data } = await api.post(
        "/auth/solicitar-verificacion/",
        { password }
      );

      setMensaje(data.detalle);
      setPassword("");
    } catch (err) {
      setErrores(mensajesDeError(err));
    } finally {
      setCargando(false);
    }
  };

  return (
    <div className="tarjeta">
      <h1>Seguridad de mi cuenta</h1>

      <Errores lista={errores} />

      {perfil && (
        <>
          <p>
            <strong>Nombre:</strong> {perfil.nombre}
          </p>

          <p>
            <strong>Correo electrónico:</strong>{" "}
            {perfil.correo}
          </p>

          {perfil.correo_verificado ? (
            <div className="alerta info">
              Tu correo electrónico está verificado.
              Puedes recuperar tu contraseña de
              forma segura.
            </div>
          ) : (
            <>
              <div className="alerta info">
                Tu correo electrónico todavía no está
                verificado. Verifícalo para habilitar
                la recuperación de contraseña.
              </div>

              <form onSubmit={enviar}>
                <Campo etiqueta="Contraseña actual">
                  <input
                    type="password"
                    value={password}
                    onChange={(e) =>
                      setPassword(e.target.value)
                    }
                    autoComplete="current-password"
                    required
                  />
                </Campo>

                <button
                  className="btn"
                  disabled={cargando}
                >
                  {cargando
                    ? "Enviando..."
                    : "Verificar mi correo"}
                </button>
              </form>

              {mensaje && (
                <div className="alerta info" role="status">
                  {mensaje}
                </div>
              )}
            </>
          )}
        </>
      )}

      <p>
        <button
          className="btn sec"
          onClick={cargarPerfil}
        >
          Actualizar estado
        </button>
      </p>
    </div>
  );
}