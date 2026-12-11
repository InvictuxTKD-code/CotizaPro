"""CP-19, parte 2: la aplicación opera sobre el servidor restaurado (puerto 8001): inicio de sesión, listado, detalle y PDF de una cotización."""
import json, urllib.request
B = "http://127.0.0.1:8001/api"
def req(m, r, t=None, b=None):
    h = {"Content-Type": "application/json"}; t and h.update(Authorization="Bearer " + t)
    q = urllib.request.Request(B + r, data=json.dumps(b).encode() if b else None, headers=h, method=m)
    with urllib.request.urlopen(q, timeout=30) as x: return x.status, x.read()
c, d = req("POST", "/auth/login/", b={"correo": "admin2@x.cl", "password": "ClaveSegura123"}); tok = json.loads(d)["access"]; print("login administrador:", c)
c, d = req("GET", "/cotizaciones/", tok); j = json.loads(d); lst = j["results"] if isinstance(j, dict) else j; print("listado de cotizaciones:", c, "| registros visibles:", j.get("count", len(lst)) if isinstance(j, dict) else len(lst))
cid = lst[0]["id"]; c, d = req("GET", f"/cotizaciones/{cid}/", tok); print("detalle:", c, "| total:", json.loads(d)["total"])
c, d = req("GET", f"/cotizaciones/{cid}/pdf/", tok); print("PDF:", c, d[:4])
