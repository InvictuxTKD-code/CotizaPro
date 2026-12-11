"""Siembra datos de prueba en PostgreSQL: 2 administradores, 1 supervisor, 25 clientes y un catálogo mínimo."""
import os, sys, django
sys.path.insert(0, "/home/claude/invictuxtkd-code/cotizapro/backend")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()
from apps.usuarios.models import Rol, Usuario
from apps.clientes.models import Cliente
from apps.cotizaciones.models import TipoAcabado
from apps.inventario.models import Material
CLAVE = "ClaveSegura123"
def mk(correo, rol):
    u = Usuario.objects.create_user(correo, CLAVE, nombre=correo, rol=rol); u.correo_verificado = True; u.save(); return u
mk("admin1@x.cl", Rol.ADMINISTRADOR); mk("admin2@x.cl", Rol.ADMINISTRADOR); mk("sup@x.cl", Rol.EJECUTIVO)
def dv(n):
    s, m = 0, 2
    for d in reversed(str(n)): s += int(d) * m; m = 2 if m == 7 else m + 1
    r = 11 - s % 11; return "0" if r == 11 else "K" if r == 10 else str(r)
for i in range(25):
    u = mk(f"cli{i:02d}@x.cl", Rol.CLIENTE); n = 12000000 + i
    Cliente.objects.create(usuario=u, tipo="PARTICULAR", nombre_razon_social=f"Cliente {i}", rut=f"{n}-{dv(n)}", correo_contacto=u.correo)
latex = Material.objects.create(nombre="Látex", categoria="Pintura", unidad="galón", precio_unitario=20000, stock_actual=1000, stock_minimo=5)
TipoAcabado.objects.create(nombre="Pintura látex", unidad="M2", precio_unitario=4500, precio_mano_obra=2500, material=latex, rendimiento_m2=34)
print("sembrado OK")
