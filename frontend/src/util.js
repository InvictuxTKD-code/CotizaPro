export const clp = (n) => (n == null ? "—" : "$" + Math.round(Number(n)).toLocaleString("es-CL"));
export const num = (n, d = 2) => (n == null ? "—" : Number(n).toLocaleString("es-CL", { maximumFractionDigits: d }));
export const fecha = (iso) => (iso ? new Date(iso).toLocaleDateString("es-CL", { day: "2-digit", month: "2-digit", year: "numeric" }) : "—");
export const fechaHora = (iso) => (iso ? new Date(iso).toLocaleString("es-CL", { dateStyle: "short", timeStyle: "short" }) : "—");
export const cod = (id) => `COD-${String(id).padStart(3, "0")}`;
export const ROL = { CLIENTE: "Cliente", EJECUTIVO: "Supervisor", ADMINISTRADOR: "Administrador" };

// RUT chileno: formato visual y validación del dígito verificador (el backend vuelve a validar).
export function limpiarRut(v) { return (v || "").replace(/[^0-9kK]/g, "").toUpperCase(); }
export function formatearRut(v) {
  const l = limpiarRut(v);
  if (l.length < 2) return l;
  return `${l.slice(0, -1).replace(/\B(?=(\d{3})+(?!\d))/g, ".")}-${l.slice(-1)}`;
}
export function rutValido(v) {
  const l = limpiarRut(v);
  if (!/^\d{6,8}[0-9K]$/.test(l)) return false;
  let suma = 0, factor = 2;
  for (const d of l.slice(0, -1).split("").reverse()) { suma += Number(d) * factor; factor = factor === 7 ? 2 : factor + 1; }
  const r = 11 - (suma % 11);
  return l.slice(-1) === (r === 11 ? "0" : r === 10 ? "K" : String(r));
}
