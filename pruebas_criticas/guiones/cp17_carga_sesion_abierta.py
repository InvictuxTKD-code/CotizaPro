"""CP-17 variante: todos inician sesión primero; luego los 25 operan a la vez (régimen estable). Criterio:
ver detalle y descargar el PDF. Criterio: la API responde en menos de 1 segundo."""
import json, statistics as st, sys, threading, time, urllib.request
B = "http://127.0.0.1:8000/api"; USUARIOS = 25; RONDAS = 5
lat = {"login": [], "listar": [], "crear": [], "detalle": [], "pdf": []}; errores = []; lock = threading.Lock()
barrera = threading.Barrier(USUARIOS); barrera2 = threading.Barrier(USUARIOS)

def req(met, ruta, tok=None, body=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    r = urllib.request.Request(B + ruta, data=json.dumps(body).encode() if body is not None else None, headers=h, method=met)
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(r, timeout=30) as x: data = x.read(); code = x.status
    except urllib.error.HTTPError as e: data = e.read(); code = e.code
    return code, data, time.perf_counter() - t

def usuario(i):
    barrera.wait()
    c, d, t = req("POST", "/auth/login/", body={"correo": f"cli{i:02d}@x.cl", "password": "ClaveSegura123"})
    with lock: lat["login"].append(t)
    if c != 200: errores.append(("login", c)); return
    tok = json.loads(d)["access"]; barrera2.wait()
    for _ in range(RONDAS):
        c, d, t = req("GET", "/cotizaciones/", tok); 
        with lock: lat["listar"].append(t); c != 200 and errores.append(("listar", c))
        body = {"nombre_obra": "Obra carga", "direccion_obra": "Calle 1", "ciudad": "Valdivia", "origen_materiales": "EMPRESA",
                "detalles": [{"descripcion": "Muros", "textura": "NORMAL", "cantidad": "100", "tipo_acabado": 1}]}
        c, d, t = req("POST", "/cotizaciones/", tok, body)
        with lock: lat["crear"].append(t); c != 201 and errores.append(("crear", c, d[:80]))
        if c != 201: continue
        cid = json.loads(d)["id"]
        c, d, t = req("GET", f"/cotizaciones/{cid}/", tok)
        with lock: lat["detalle"].append(t); c != 200 and errores.append(("detalle", c))
        c, d, t = req("GET", f"/cotizaciones/{cid}/pdf/", tok)
        with lock: lat["pdf"].append(t); (c != 200 or d[:4] != b"%PDF") and errores.append(("pdf", c))

t0 = time.perf_counter(); hs = [threading.Thread(target=usuario, args=(i,)) for i in range(USUARIOS)]
[h.start() for h in hs]; [h.join() for h in hs]; total = time.perf_counter() - t0
print(f"Usuarios simultáneos: {USUARIOS} | rondas por usuario: {RONDAS} | duración total: {total:.2f} s")
print(f"{'Operación':<10}{'N':>5}{'Prom (ms)':>11}{'Mediana':>9}{'P95':>8}{'Máx':>8}")
todo = []
for k, v in lat.items():
    if not v: continue
    v2 = sorted(v); p95 = v2[int(len(v2) * 0.95) - 1]
    print(f"{k:<10}{len(v):>5}{st.mean(v)*1000:>11.0f}{st.median(v)*1000:>9.0f}{p95*1000:>8.0f}{max(v)*1000:>8.0f}")
    if k != "pdf": todo += v
n = sum(len(v) for v in lat.values())
print(f"Solicitudes totales: {n} | errores: {len(errores)} {errores[:3]}")
print(f"API (sin PDF): máximo {max(todo)*1000:.0f} ms; {sum(1 for x in todo if x < 1)}/{len(todo)} bajo 1 s")
print(f"Throughput: {n/total:.1f} solicitudes/s")
