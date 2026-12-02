"""Prueba 7: respaldar, restaurar con otro nombre y consultar desde Python.

Ejecutar: python respaldo_restauracion.py
Opcional: --venta 54 elige la venta a consultar; por defecto usa la última.
Opcional: --sin-pausas ejecuta sin esperar capturas.
Usa la base indicada en la configuración de la aplicación.
"""
import argparse
from configparser import ConfigParser
from datetime import datetime
import os
from pathlib import Path
import shutil
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "aplicacion"))
import conexion
import servicios
from ejecutar_pruebas import comprobar, pausa, mostrar_filas


def nombre_sql(nombre):
    """Los nombres de bases se delimitan con corchetes."""
    return "[" + nombre.replace("]", "]]") + "]"


def texto_sql(texto):
    """Las rutas se escriben como literales de texto SQL."""
    return "N'" + texto.replace("'", "''") + "'"


def ejecutar_sql(cursor, sql, instrucciones):
    """Guardar el SQL utilizado y consumir los mensajes de BACKUP/RESTORE."""
    instrucciones.append(sql)
    cursor.execute(sql)
    while cursor.nextset():
        pass


def ejecutar(venta=None, sin_pausas=False):
    cn = conexion.conectar()
    cn.autocommit = True  # BACKUP y RESTORE se ejecutan fuera de una transacción.
    instrucciones = []
    marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    carpeta = BASE / ("recuperacion_" + marca)
    carpeta.mkdir()
    try:
        cursor = cn.cursor()
        origen = cursor.execute("SELECT DB_NAME()").fetchone()[0]
        if venta is None:
            venta = cursor.execute("SELECT MAX(IdVenta) FROM dbo.Ventas").fetchone()[0]
        comprobar(venta is not None, "Registre una venta antes de probar la recuperación.")
        original = servicios.consultar_venta(venta)
        destino = "Ventas_Restaurada_" + marca
        print("Base original:", origen)
        print("Base nueva:   ", destino)
        print("Venta que se comprobará:", venta)
        cursor.execute("USE master")
        ruta_backup, ruta_datos = cursor.execute("""
            SELECT CAST(SERVERPROPERTY('InstanceDefaultBackupPath') AS nvarchar(4000)),
                   CAST(SERVERPROPERTY('InstanceDefaultDataPath') AS nvarchar(4000))
        """).fetchone()
        comprobar(bool(ruta_backup and ruta_datos), "SQL Server debe tener rutas predeterminadas.")
        archivo = str(Path(ruta_backup) / (destino + ".bak"))

        print("\n1. RESPALDO\nEsperado: guardar una copia completa y verificar su integridad.")
        ejecutar_sql(cursor, f"BACKUP DATABASE {nombre_sql(origen)} TO DISK={texto_sql(archivo)} "
                     "WITH COPY_ONLY,CHECKSUM;", instrucciones)
        ejecutar_sql(cursor, f"RESTORE VERIFYONLY FROM DISK={texto_sql(archivo)} WITH CHECKSUM;",
                     instrucciones)
        print("Respaldo verificado:", archivo)
        pausa(sin_pausas)

        print("\n2. RESTAURACIÓN\nEsperado: recuperar el respaldo en una base nueva.")
        archivos = cursor.execute(f"RESTORE FILELISTONLY FROM DISK={texto_sql(archivo)}").fetchall()
        movimientos = []
        for numero, fila in enumerate(archivos):
            extension = ".ldf" if fila.Type == "L" else ".mdf"
            ruta = str(Path(ruta_datos) / f"{destino}_{numero}{extension}")
            movimientos.append(f"MOVE {texto_sql(fila.LogicalName)} TO {texto_sql(ruta)}")
        ejecutar_sql(cursor, f"RESTORE DATABASE {nombre_sql(destino)} FROM DISK={texto_sql(archivo)} "
                     "WITH " + ", ".join(movimientos) + ",RECOVERY,CHECKSUM;", instrucciones)
        print("Base restaurada:", destino)

        # Comparamos las filas en ambos sentidos para detectar datos faltantes o sobrantes.
        for tabla in ("Clientes", "Productos", "Ventas", "DetalleVenta", "Bitacora"):
            for izquierda, derecha in ((origen, destino), (destino, origen)):
                sql = (f"SELECT COUNT(*) FROM (SELECT * FROM {nombre_sql(izquierda)}.dbo.{tabla} "
                       f"EXCEPT SELECT * FROM {nombre_sql(derecha)}.dbo.{tabla}) diferencias")
                instrucciones.append(sql)
                diferencias = cursor.execute(sql).fetchone()[0]
                comprobar(diferencias == 0, f"Hay diferencias en {tabla}.")
            print(f"SQL - {tabla}: cero diferencias en ambos sentidos.")
        pausa(sin_pausas)
    finally:
        cn.close()
        (carpeta / "instrucciones.sql").write_text("\nGO\n".join(instrucciones), encoding="utf-8")

    # Reutilizamos la configuración de conexión y cambiamos solamente la base destino.
    anterior = os.environ.get("VENTAS_CONFIG")
    ruta_config = anterior or BASE.parent / "aplicacion" / "config.ini"
    config = ConfigParser(interpolation=None)
    config.read(ruta_config, encoding="utf-8-sig")
    config["sqlserver"]["database"] = destino
    config_copia = carpeta / "config.restaurada.ini"
    with config_copia.open("w", encoding="utf-8") as salida:
        config.write(salida)
    try:
        os.environ["VENTAS_CONFIG"] = str(config_copia)
        encabezado, detalles = servicios.consultar_venta(venta)
        comprobar((encabezado, detalles) == original, "La consulta restaurada difiere de la original.")
        print("\n3. CONSULTA DESDE PYTHON\nEsperado: recuperar la misma venta desde la copia.")
        mostrar_filas("Encabezado - venta | fecha | cliente | nombre | total", [encabezado])
        mostrar_filas("Detalle - producto | nombre | cantidad | precio | subtotal", detalles)
        print("APROBADA - respaldo, restauración y consulta coinciden.")
        pausa(sin_pausas)
    finally:
        if anterior is None:
            os.environ.pop("VENTAS_CONFIG", None)
        else:
            os.environ["VENTAS_CONFIG"] = anterior

    # En un servidor local se entrega además una copia del .bak en esta carpeta.
    if Path(archivo).is_file():
        shutil.copy2(archivo, carpeta / "respaldo.bak")
        print("Copia del respaldo:", carpeta / "respaldo.bak")
    else:
        print("El .bak está en el servidor SQL. Copie el archivo desde:", archivo)
    print("Instrucciones y configuración guardadas en:", carpeta)


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--venta", type=int)
    argumentos.add_argument("--sin-pausas", action="store_true")
    opciones = argumentos.parse_args()
    try:
        ejecutar(opciones.venta, opciones.sin_pausas)
    except Exception as error:
        print(f"PRUEBA DETENIDA: {type(error).__name__}: {error}")
        sys.exit(1)

