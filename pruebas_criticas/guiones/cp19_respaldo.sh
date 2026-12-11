#!/bin/bash
# CP-19: respaldo de PostgreSQL restaurado en un servidor limpio (clúster nuevo, puerto 5434, sin datos previos).
B=/usr/lib/postgresql/16/bin; H="-h 127.0.0.1"
rm -rf /home/claude/pg2 && mkdir /home/claude/pg2 && chown postgres /home/claude/pg2
su postgres -s /bin/bash -c "$B/initdb -D /home/claude/pg2/data -A trust >/dev/null && $B/pg_ctl -D /home/claude/pg2/data -o '-p 5434' -l /home/claude/pg2/log -w start >/dev/null"
psql $H -p 5434 -U postgres -qc "create user cotizapro superuser password 'cotizapro'" -c "create database cotizapro owner cotizapro"
echo "== Respaldo (pg_dump, formato custom) =="; t0=$(date +%s.%N)
pg_dump $H -p 5433 -U cotizapro -Fc cotizapro -f respaldo.dump; t1=$(date +%s.%N)
printf "Tamaño del respaldo: %s bytes | tiempo de respaldo: %.2f s\n" $(stat -c %s respaldo.dump) $(echo "$t1-$t0"|bc)
echo "== Restauración en servidor limpio =="; t2=$(date +%s.%N)
pg_restore $H -p 5434 -U cotizapro -d cotizapro --no-owner respaldo.dump 2>&1 | tail -2; t3=$(date +%s.%N)
printf "Tiempo de restauración: %.2f s\n" $(echo "$t3-$t2"|bc)
Q="select table_name, (xpath('/row/c/text()', query_to_xml('select count(*) c from '||table_name, false, true, '')))[1]::text from information_schema.tables where table_schema='public' and table_type='BASE TABLE' order by 1"
psql $H -p 5433 -U cotizapro cotizapro -At -F' ' -c "$Q" > conteo_origen.txt; psql $H -p 5434 -U cotizapro cotizapro -At -F' ' -c "$Q" > conteo_restaurado.txt
echo "== Integridad: filas por tabla (origen vs restaurado) =="; diff conteo_origen.txt conteo_restaurado.txt && echo "IDÉNTICO: $(wc -l < conteo_origen.txt) tablas, $(awk '{s+=$2} END{print s}' conteo_origen.txt) filas en total"
echo "Totales (suma de cotizaciones y stock) origen / restaurado:"
for p in 5433 5434; do psql $H -p $p -U cotizapro cotizapro -Atc "select (select sum(total) from cotizacion), (select sum(stock_actual) from material), (select count(*) from movimiento_inventario)"; done
