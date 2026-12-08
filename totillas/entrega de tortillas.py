import sqlite3
from datetime import datetime, timedelta

conexion = sqlite3.connect("entregas_tortilleria1.db")
cursor = conexion.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS entregas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT,
    fecha_hora TEXT,
    usuario TEXT,
    cantidad INTEGER,
    total REAL
)
""")

try:
    cursor.execute("ALTER TABLE entregas ADD COLUMN fecha_hora TEXT")
    conexion.commit()
except sqlite3.OperationalError:
    pass

VALOR_KILO = 25
META_BONO = 10
BONO = 200  
carga = 0
entregado = 0

empleados = {
    1103: "Luis",
    1010: "Julio",
    1200: "Raul"
}

def pedir_entero(mensaje):
    while True:
        try:
            return int(input(mensaje))
        except ValueError:
            print("Error: ingresa solo numeros.")

def formato_tiempo(segundos):
    segundos = int(segundos)
    horas = segundos // 3600
    minutos = (segundos % 3600) // 60
    segs = segundos % 60
    if horas > 0:
        return f"{horas} h {minutos} min {segs} seg"
    elif minutos > 0:
        return f"{minutos} min {segs} seg"
    else:
        return f"{segs} seg"

def semana_actual():
    hoy = datetime.now().date()
    lunes = hoy - timedelta(days=hoy.weekday())  
    domingo = lunes + timedelta(days=6)
    return lunes.strftime("%Y-%m-%d"), domingo.strftime("%Y-%m-%d"), lunes, domingo

def contar_entregas_semana(usuario_nombre):
    lunes_str, domingo_str, _, _ = semana_actual()
    cursor.execute("""
        SELECT COUNT(*) FROM entregas 
        WHERE usuario = ? AND fecha BETWEEN ? AND ?
    """, (usuario_nombre, lunes_str, domingo_str))
    return cursor.fetchone()[0]

def mostrar_progreso_bono(usuario_nombre):
    total_entregas = contar_entregas_semana(usuario_nombre)
    faltan = META_BONO - total_entregas
    lunes, domingo, _, _ = semana_actual()
    print(f"\n--- PROGRESO BONO SEMANAL DE {usuario_nombre} ---")
    print(f"Semana: {lunes} al {domingo}")
    print(f"Entregas esta semana: {total_entregas} / {META_BONO}")
    if faltan <= 0:
        print(f"¡FELICIDADES! Ya alcanzaste la meta y ganaste tu bono de ${BONO} esta semana")
    else:
        print(f"Te faltan {faltan} entregas para ganar tu bono de ${BONO} esta semana")
    return faltan

def mostrar_ranking_rapidez():
    lunes_str, domingo_str, lunes, domingo = semana_actual()
    print(f"\n--- RANKING DE RAPIDEZ - SEMANA {lunes} al {domingo} ---")
    print("Se calcula con el tiempo promedio entre cada entrega")

    cursor.execute("""
        SELECT usuario, fecha_hora FROM entregas 
        WHERE fecha BETWEEN ? AND ?
        ORDER BY usuario, id
    """, (lunes_str, domingo_str))
    filas = cursor.fetchall()

    if not filas:
        print("No hay entregas esta semana todavia.")
        return

    
    datos = {}
    for usuario_db, fh in filas:
        if usuario_db not in datos:
            datos[usuario_db] = []
        if fh:
            datos[usuario_db].append(datetime.strptime(fh, "%Y-%m-%d %H:%M:%S"))

    ranking = []
    for usuario_db, tiempos in datos.items():
        if len(tiempos) < 2:
            promedio = 0
            texto = "Solo 1 entrega, aun sin promedio"
        else:
            diffs = []
            for i in range(1, len(tiempos)):
                diffs.append((tiempos[i] - tiempos[i-1]).total_seconds())
            promedio = sum(diffs) / len(diffs)
            texto = formato_tiempo(promedio)

        ranking.append((usuario_db, len(tiempos), promedio, texto))

    
    ranking.sort(key=lambda x: x[2] if x[2] > 0 else 999999)

    medallas = ["#1", "#2", "#3"]
    for i, (usuario_db, num, prom, texto) in enumerate(ranking):
        medalla = medallas[i] if i < 3 else f"{i+1}."
        print(f"{medalla} {usuario_db} - {num} entregas - Promedio: {texto}")

    ganador = ranking[0]
    if ganador[2] > 0:
        print(f"\n¡{ganador[0]} va ganando esta semana con {ganador[3]} por entrega!")

def mostrar_entregas_del_dia():
    hoy = datetime.now().strftime("%Y-%m-%d")
    print(f"\n--- ENTREGAS DEL DIA {hoy} ---")
    cursor.execute("""
        SELECT id, usuario, cantidad, total, fecha_hora
        FROM entregas WHERE fecha = ? ORDER BY id
    """, (hoy,))
    resultados = cursor.fetchall()
    if not resultados:
        print("No hay entregas registradas hoy.")
        return
    anterior = None
    for id_e, usuario_db, cant, total, fh in resultados:
        if fh:
            hora_mostrar = fh[11:19]
            dt_actual = datetime.strptime(fh, "%Y-%m-%d %H:%M:%S")
        else:
            hora_mostrar = "--:--:--"
            dt_actual = None
        if anterior is None or dt_actual is None:
            tiempo_txt = "Primera entrega del dia"
        else:
            diff = (dt_actual - anterior).total_seconds()
            tiempo_txt = f"Tardo: {formato_tiempo(diff)}"
        print(f"#{id_e} | {hora_mostrar} | {usuario_db} | {cant} kilos | ${total:.2f} | {tiempo_txt}")
        if dt_actual:
            anterior = dt_actual

def mostrar_total_del_dia():
    hoy = datetime.now().strftime("%Y-%m-%d")
    print(f"\n--- TOTAL DEL DIA {hoy} POR REPARTIDOR ---")
    cursor.execute("""
        SELECT usuario, SUM(cantidad), SUM(total), COUNT(*)
        FROM entregas WHERE fecha = ? GROUP BY usuario
    """, (hoy,))
    resultados = cursor.fetchall()
    if not resultados:
        print("No hay entregas registradas hoy.")
        return
    total_kilos = 0
    total_dinero = 0
    for usuario_db, kilos, total, num_entregas in resultados:
        print(f"{usuario_db}: {num_entregas} entregas - {kilos} kilos - ${total:.2f}")
        total_kilos += kilos
        total_dinero += total
    print("-----------------------------------")
    print(f"TOTAL GENERAL: {total_kilos} kilos - ${total_dinero:.2f}")


opcionprincipal = input("Seleccione una opcion (1. Ingresar usuario, 2. Salir): ")
if opcionprincipal == "2":
    print("Saliendo del programa. ¡Hasta luego!")
    conexion.close()
    raise SystemExit
elif opcionprincipal != "1":
    print("Opcion no valida.")
    conexion.close()
    raise SystemExit

while True:
    empleadon = pedir_entero("Ingrese el numero de empleado: ")
    if empleadon in empleados:
        usuario = empleados[empleadon]
        print("Bienvenido:", usuario)
        break
    print("Empleado no encontrado, intente de nuevo.")

mostrar_progreso_bono(usuario)

while True:
    cargac = pedir_entero("Ingrese la cantidad de kilos de tortilla: ")
    if cargac < 0:
        print("La cantidad no puede ser negativa.")
    else:
        carga = cargac
        break

print("Buen viaje, que tenga un buen dia")
print("Kilos actuales:", carga)
print("Valor total de la carga: $", VALOR_KILO * carga)

while True:
    print("\n1. Registrar entrega")
    print("2. Consultar kilos restantes")
    print("3. Ver entregas del dia")
    print("4. Ver mi progreso para el bono semanal")
    print("5. Ver ranking de rapidez")
    print("6. Salir")
    opcion = input("Seleccione una opcion: ")

    if opcion == "1":
        enta = pedir_entero("Ingrese los kilos de tortilla entregados: ")
        if enta < 0:
            print("La cantidad no puede ser negativa.")
        elif enta > carga:
            print("No hay suficientes kilos para entregar esa cantidad.")
        else:
            entregado += enta
            carga -= enta
            precioe = VALOR_KILO * enta
            ahora = datetime.now()
            fecha = ahora.strftime("%Y-%m-%d")
            fecha_hora = ahora.strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("SELECT fecha_hora FROM entregas WHERE usuario = ? ORDER BY id DESC LIMIT 1", (usuario,))
            ultimo = cursor.fetchone()
            if ultimo and ultimo[0]:
                dt_anterior = datetime.strptime(ultimo[0], "%Y-%m-%d %H:%M:%S")
                diff = (ahora - dt_anterior).total_seconds()
                print(f"Tiempo que tardaste en esta entrega: {formato_tiempo(diff)}")
            else:
                print("Esta es tu primera entrega registrada.")

            print("Entrega registrada. Kilos entregados:", enta)
            print("Valor de la entrega: $", precioe)
            cursor.execute(
                "INSERT INTO entregas(fecha, fecha_hora, usuario, cantidad, total) VALUES (?, ?, ?, ?, ?)",
                (fecha, fecha_hora, usuario, enta, precioe)
            )
            conexion.commit()
            print("Entrega guardada correctamente")
            mostrar_progreso_bono(usuario)

    elif opcion == "2":
        print("Kilos restantes:", carga)
        print("Kilos entregados:", entregado)

    elif opcion == "3":
        mostrar_entregas_del_dia()

    elif opcion == "4":
        mostrar_progreso_bono(usuario)

    elif opcion == "5":
        mostrar_ranking_rapidez()

    elif opcion == "6":
        mostrar_total_del_dia()
        mostrar_progreso_bono(usuario)
        mostrar_ranking_rapidez()
        print("Saliendo del programa. ¡Hasta luego!")
        break
    else:
        print("Opcion no valida.")

conexion.close()
