// Contenido editable de la página de bienvenida y de la política de privacidad.
// Los textos son un borrador: deben ser revisados y aprobados por la empresa antes de publicarse.

export const EMPRESA = {
  nombre: "M y C Revestimientos y Pinturas SpA",
  rut: "78.136.827-K",
  ciudad: "Valdivia, Región de Los Ríos",
  // Completar con los datos reales (si quedan vacíos, no se muestran en el sitio):
  correo: "",
  telefono: "",
  direccion: "",
};

export const QUIENES_SOMOS = [
  "M y C Revestimientos y Pinturas SpA es una empresa de Valdivia, Región de Los Ríos, especializada en la ejecución de obras de terminaciones: pintura, revestimientos, estucos y acabados para edificaciones.",
  "Trabajamos con constructoras y con particulares, ofreciendo presupuestos claros y detallados, con una ejecución ordenada y el cumplimiento de los plazos acordados.",
  "Con CotizaPro, nuestra plataforma de cotización en línea, puedes solicitar tu presupuesto en minutos, revisarlo, descargarlo en PDF y hacer seguimiento de su estado.",
];

export const VALORES = [
  { titulo: "Presupuestos transparentes", texto: "Cada trabajo se detalla por metro cuadrado o lineal, con su precio por metro, el neto, el IVA y un total estimado de la obra, que se confirma tras la medición en terreno." },
  { titulo: "Obra vendida o mano de obra", texto: "Puedes contratar el trabajo con materiales incluidos o solo la mano de obra, según tu proyecto." },
  { titulo: "Atención cercana", texto: "Un Supervisor de M y C coordina las mediciones en terreno y resuelve tus dudas." },
];

export const SERVICIOS = [
  { titulo: "Pintura de interiores", texto: "Muros y cielos con terminaciones lisas o texturadas, látex y esmaltes." },
  { titulo: "Pintura de exteriores", texto: "Fachadas y superficies expuestas, con sistemas pensados para el clima del sur." },
  { titulo: "Revestimientos", texto: "Aplicación de revestimientos y acabados decorativos y de protección." },
  { titulo: "Estucos y afinado", texto: "Preparación y reparación de superficies para dejarlas listas para pintar." },
  { titulo: "Terminaciones en obra", texto: "Trabajo coordinado con constructoras para cumplir los hitos de cada proyecto." },
  { titulo: "Obras en altura y fachadas", texto: "Consulta por proyectos especiales: te derivamos con un Supervisor." },
];

// Galería de obras realizadas en Valdivia. Cómo agregar una:
//   1) Copiar la foto a  frontend/public/obras/  (ej: edificio-costanera.jpg)
//   2) Agregar una línea:  { titulo: "Edificio Costanera", lugar: "Valdivia", foto: "/obras/edificio-costanera.jpg" }
//   Para un video propio: video: "/obras/recorrido.mp4"   ·   para YouTube: youtube: "ID_DEL_VIDEO"
export const OBRAS = [];

export const PASOS = [
  { n: 1, titulo: "Crea tu cuenta", texto: "Regístrate como particular o constructora con tu RUT y correo." },
  { n: 2, titulo: "Describe tu obra", texto: "Indica los trabajos y los metros. Si aún no los tienes, solicita una medición." },
  { n: 3, titulo: "Recibe tu presupuesto", texto: "El sistema calcula un valor estimado y puedes descargarlo en PDF." },
];

export const POLITICA = {
  version: "1.0",
  actualizada: "Noviembre de 2026",
};
