import { Link } from "react-router-dom";
import ChatWidget from "../components/ChatWidget.jsx";
import { useAuth } from "../auth.jsx";
import { BotonTema } from "../tema.jsx";
import { EMPRESA, OBRAS, PASOS, QUIENES_SOMOS, SERVICIOS, VALORES } from "../contenido.js";

function Obra({ o }) {
  return (
    <figure className="obra">
      {o.youtube ? <iframe title={o.titulo} src={`https://www.youtube-nocookie.com/embed/${o.youtube}`} allowFullScreen loading="lazy" />
        : o.video ? <video src={o.video} controls preload="metadata" />
          : <img src={o.foto} alt={o.titulo} loading="lazy" />}
      <figcaption><strong>{o.titulo}</strong>{o.lugar && <span>{o.lugar}</span>}</figcaption>
    </figure>
  );
}

export default function Landing() {
  const { usuario } = useAuth();
  const cotizar = usuario ? "/" : "/registro";
  return (
    <div className="landing">
      <header className="lp-top">
        <a href="#inicio" className="lp-marca"><span className="placa"><img src="/logo.png" alt="M y C Pinturas" /></span><strong>M y C</strong></a>
        <nav aria-label="Secciones">
          <a href="#quienes-somos">Quiénes somos</a><a href="#servicios">Servicios</a><a href="#obras">Obras</a><a href="#como-cotizar">Cómo cotizar</a>
        </nav>
        <div className="lp-acciones">
          <BotonTema />
          {usuario ? <Link className="btn dorado peq" to="/">Ir a mi panel</Link> : <><Link className="btn sec peq lp-ingresar" to="/login">Ingresar</Link><Link className="btn dorado peq" to="/registro">Cotizar</Link></>}
        </div>
      </header>

      <section id="inicio" className="lp-hero">
        <div>
          <p className="lp-etiqueta">Valdivia · Región de Los Ríos</p>
          <h1>Pintura y revestimientos con presupuestos claros</h1>
          <p>Cotiza tu obra en línea, revisa el detalle por trabajo y descarga tu presupuesto en PDF. Atendemos a constructoras y particulares.</p>
          <div className="acciones">
            <Link className="btn dorado" to={cotizar}>{usuario ? "Ir a mis cotizaciones" : "Cotizar mi obra"}</Link>
            {!usuario && <Link className="btn sec lp-claro" to="/login">Ya tengo cuenta</Link>}
          </div>
        </div>
        <div className="lp-logo"><img src="/logo.png" alt="Logo M y C Revestimientos y Pinturas" /></div>
      </section>

      <section id="quienes-somos" className="lp-seccion">
        <h2>Quiénes somos</h2>
        <div className="lp-dos">
          <div>{QUIENES_SOMOS.map((t, i) => <p key={i}>{t}</p>)}</div>
          <ul className="lp-valores">{VALORES.map((v) => <li key={v.titulo}><strong>{v.titulo}</strong><span>{v.texto}</span></li>)}</ul>
        </div>
      </section>

      <section id="servicios" className="lp-seccion alt">
        <h2>Nuestros trabajos</h2>
        <div className="lp-grid">{SERVICIOS.map((s) => <article key={s.titulo} className="lp-card"><h3>{s.titulo}</h3><p>{s.texto}</p></article>)}</div>
      </section>

      <section id="obras" className="lp-seccion">
        <h2>Obras en Valdivia</h2>
        {OBRAS.length === 0
          ? <div className="lp-vacio"><img src="/logo.png" alt="" /><p>Muy pronto publicaremos aquí fotos y videos de las obras realizadas en Valdivia.</p></div>
          : <div className="lp-obras">{OBRAS.map((o) => <Obra key={o.titulo} o={o} />)}</div>}
      </section>

      <section id="como-cotizar" className="lp-seccion alt">
        <h2>Cómo cotizar</h2>
        <ol className="lp-pasos">{PASOS.map((p) => <li key={p.n}><span>{p.n}</span><strong>{p.titulo}</strong><p>{p.texto}</p></li>)}</ol>
        <p className="centro"><Link className="btn" to={cotizar}>{usuario ? "Ir a mi panel" : "Crear mi cuenta y cotizar"}</Link></p>
        <p className="centro suave">¿Dudas? Usa el asistente virtual (botón «Asistente», abajo a la derecha).</p>
      </section>

      <footer className="lp-footer">
        <div className="lp-footer-grid">
          <div>
            <span className="placa"><img src="/logo.png" alt="M y C Pinturas" /></span>
            <p><strong>{EMPRESA.nombre}</strong><br />RUT {EMPRESA.rut}<br />{EMPRESA.ciudad}</p>
            {EMPRESA.direccion && <p>{EMPRESA.direccion}</p>}
            {EMPRESA.telefono && <p>Tel. {EMPRESA.telefono}</p>}
            {EMPRESA.correo && <p><a href={`mailto:${EMPRESA.correo}`}>{EMPRESA.correo}</a></p>}
          </div>
          <div>
            <h3>Cotiza con nosotros</h3>
            <ul>
              <li><Link to="/login">Ingresar</Link></li>
              <li><Link to="/registro">Crear cuenta</Link></li>
              <li><Link to={cotizar}>Cotizar mi obra</Link></li>
            </ul>
          </div>
          <div>
            <h3>Información</h3>
            <ul>
              <li><a href="#quienes-somos">Quiénes somos</a></li>
              <li><a href="#servicios">Nuestros trabajos</a></li>
              <li><Link to="/privacidad">Política de privacidad</Link></li>
            </ul>
          </div>
        </div>
        <p className="lp-copy">© {new Date().getFullYear()} {EMPRESA.nombre}. Todos los derechos reservados.</p>
      </footer>
      <ChatWidget />
    </div>
  );
}
