"""SLA-03 / CP-11: tiempo de respuesta del asistente a preguntas frecuentes (respuesta predefinida, sin modelo), 25 consultas seguidas."""
import json, time, urllib.request, statistics as st
t = []
for q in ["¿Cómo puedo cotizar mi obra?", "¿Qué tipos de trabajo hacen?", "hola", "¿Cómo me registro?"] * 6 + ["¿Cómo puedo cotizar mi obra?"]:
    q_ = urllib.request.Request("http://127.0.0.1:8000/api/chat/mensaje/", data=json.dumps({"texto": q}).encode(), headers={"Content-Type": "application/json"})
    a = time.perf_counter(); r = urllib.request.urlopen(q_, timeout=30); r.read(); t.append(time.perf_counter() - a)
    time.sleep(3.2)  # límite de 20 mensajes por minuto
print(f"{len(t)} consultas | promedio {st.mean(t)*1000:.0f} ms | máximo {max(t)*1000:.0f} ms | meta < 5 s: {'cumple' if max(t) < 5 else 'no cumple'}")
