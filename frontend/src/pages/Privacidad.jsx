import { Link } from "react-router-dom";
import { BotonTema } from "../tema.jsx";
import { EMPRESA, POLITICA } from "../contenido.js";

export default function Privacidad() {
  const contacto = [EMPRESA.correo, EMPRESA.telefono].filter(Boolean).join(" · ");
  return (
    <div className="login-pagina" style={{ alignItems: "start" }}>
      <BotonTema flotante />
      <article className="tarjeta politica">
        <p className="migas"><Link to="/inicio">← Volver al inicio</Link></p>
        <h1>Política de privacidad y tratamiento de datos personales</h1>
        <p className="suave">Versión {POLITICA.version} · Actualizada: {POLITICA.actualizada}</p>

        <h2>1. Responsable</h2>
        <p>{EMPRESA.nombre}, RUT {EMPRESA.rut}, {EMPRESA.ciudad}. {contacto ? `Contacto: ${contacto}.` : "Puedes contactarnos a través del asistente virtual de este sitio o de la oficina de la empresa."}</p>

        <h2>2. Qué datos recopilamos</h2>
        <ul>
          <li>Datos de tu cuenta: nombre, RUT, correo electrónico, teléfono y tipo de cliente (particular o constructora).</li>
          <li>Datos de tus solicitudes: dirección y características de la obra, trabajos y medidas que ingresas.</li>
          <li>Conversaciones con el asistente virtual y, si lo decides, el correo o teléfono que dejes para que te contactemos.</li>
          <li>Tu nota de satisfacción (1 a 5) y comentario opcional al descargar un presupuesto.</li>
        </ul>

        <h2>3. Para qué los usamos</h2>
        <ul>
          <li>Crear y administrar tu cuenta, y emitir, aprobar y dar seguimiento a tus cotizaciones.</li>
          <li>Contactarte para coordinar mediciones y responder tus consultas.</li>
          <li>Gestionar la ejecución de la obra y el inventario de materiales asociado.</li>
          <li>Medir y mejorar nuestro servicio mediante indicadores agregados (por ejemplo, tiempos de respuesta y satisfacción).</li>
        </ul>
        <p>No vendemos tus datos ni los usamos para fines distintos a los indicados.</p>

        <h2>4. Con quién los compartimos</h2>
        <p>Solo el personal autorizado de M y C accede a tus datos. Para el asistente virtual se utiliza un proveedor externo de inteligencia artificial: a este proveedor se le envía únicamente el texto de la conversación, <strong>sin tu RUT, correo ni teléfono</strong> (se reemplazan antes del envío). El asistente nunca calcula ni modifica precios: eso lo hace el cotizador de la plataforma.</p>

        <h2>5. Por cuánto tiempo</h2>
        <p>Conservamos tus datos mientras mantengas tu cuenta activa y durante los plazos que exijan las obligaciones legales y tributarias aplicables a los presupuestos y contratos.</p>

        <h2>6. Tus derechos</h2>
        <p>Puedes solicitar acceso, rectificación, supresión, oposición, portabilidad y bloqueo de tus datos, y retirar tu consentimiento en cualquier momento, de forma tan sencilla como lo otorgaste. Escríbenos por los canales indicados en el punto 1. Si retiras tu consentimiento, podremos cerrar tu cuenta; la información que debamos conservar por ley se mantendrá solo para ese fin.</p>

        <h2>7. Seguridad</h2>
        <p>Protegemos tu cuenta con contraseñas cifradas, bloqueo tras intentos fallidos, cierre de sesión por inactividad y registro de las operaciones sensibles.</p>

        <h2>8. Consentimiento</h2>
        <p>Al crear tu cuenta debes marcar de forma expresa la casilla de aceptación. Guardamos la fecha y la versión de esta política que aceptaste.</p>
        <p className="suave">Este texto es un borrador de apoyo para el proyecto y debe ser revisado por la empresa y su asesor legal antes de su publicación definitiva.</p>
      </article>
    </div>
  );
}
