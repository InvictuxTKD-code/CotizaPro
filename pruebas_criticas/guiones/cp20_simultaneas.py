"""CP-20 (HU04): dos administradores aprueban a la vez dos cotizaciones que usan el mismo material y el stock solo alcanza para una.
Esperado: una se aprueba (200), la otra se rechaza por stock (409) y el stock nunca queda negativo. Se repite N veces sobre PostgreSQL con 3 procesos Gunicorn.
Variante B: ambos administradores aprueban LA MISMA cotización: se descuenta una sola vez."""
import json, threading, urllib.request, collections, subprocess
B = "http://127.0.0.1:8000/api"; N = 30
def req(met, ruta, tok=None, body=None):
    h = {"Content-Type": "application/json"}; 
    if tok: h["Authorization"] = "Bearer " + tok
    r = urllib.request.Request(B + ruta, data=json.dumps(body).encode() if body is not None else None, headers=h, method=met)
    try:
        with urllib.request.urlopen(r, timeout=30) as x: return x.status, json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")
def login(c): return req("POST", "/auth/login/", body={"correo": c, "password": "ClaveSegura123"})[1]["access"]
a1, a2, cli = login("admin1@x.cl"), login("admin2@x.cl"), login("cli01@x.cl")
def sql(q): return subprocess.run(["psql", "-h", "127.0.0.1", "-p", "5433", "-U", "postgres", "cotizapro", "-Atc", q], capture_output=True, text=True).stdout.strip()
def nueva():
    c, d = req("POST", "/cotizaciones/", cli, {"nombre_obra": "Obra CP20", "direccion_obra": "X 1", "ciudad": "Valdivia", "origen_materiales": "EMPRESA",
        "detalles": [{"descripcion": "Muros", "textura": "NORMAL", "cantidad": "100", "tipo_acabado": 1}]}); assert c == 201, d; return d["id"]
def simultaneo(tareas):
    b = threading.Barrier(len(tareas)); out = [None] * len(tareas)
    def f(i, t):
        b.wait(); out[i] = req("POST", f"/cotizaciones/{t[1]}/aprobar/", t[0])[0]
    hs = [threading.Thread(target=f, args=(i, t)) for i, t in enumerate(tareas)]; [h.start() for h in hs]; [h.join() for h in hs]; return out
stock = lambda: float(sql("select stock_actual from material where nombre='Látex'"))
A, Bv = collections.Counter(), collections.Counter(); negativos = 0
for _ in range(N):
    sql("update material set stock_actual=8 where nombre='Látex'")  # cada cotización necesita 6 galones: solo alcanza para una
    c1, c2 = nueva(), nueva()
    r = simultaneo([(a1, c1), (a2, c2)]); A[tuple(sorted(r))] += 1; negativos += stock() < 0
    ok_stock = stock()
    assert ok_stock == 2.0, f"stock final inesperado {ok_stock} para {r}"
    sql("update material set stock_actual=20 where nombre='Látex'")  # B: la misma cotización, aprobada por los dos a la vez
    c3 = nueva(); r = simultaneo([(a1, c3), (a2, c3)]); Bv[tuple(sorted(r))] += 1
    assert stock() == 14.0, f"descuento doble en variante B: {stock()}"
print(f"A) Dos cotizaciones, stock para una ({N} repeticiones): resultados (códigos HTTP ordenados) -> {dict(A)}; stock negativo: {negativos}")
print(f"B) Misma cotización aprobada por ambos ({N} repeticiones): {dict(Bv)}; descuento aplicado una sola vez en todas")
print("Movimientos de inventario de tipo SALIDA registrados en B por cotización (todas):", sql("select max(n) from (select count(*) n from movimiento_inventario where cotizacion_id in (select id from cotizacion where nombre_obra='Obra CP20') group by cotizacion_id) t"))
