"""Pruebas guiadas en la terminal.

Ejecutar: python ejecutar_pruebas.py
Opcional: --cargar agrega 20 clientes, 30 productos y 50 ventas.
Opcional: --sin-pausas permite guardar toda la salida con Tee-Object.

Cada ejecución crea sus propios datos. Las ventas correctas quedan guardadas.
Las pruebas reutilizan servicios.registrar_venta, igual que el menú del proyecto.
"""
import argparse
from datetime import datetime
from decimal import Decimal
import multiprocessing as mp
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aplicacion"))
import conexion
import servicios


def consultar(sql, parametros=()):
    """Leer SQL y cerrar siempre la conexión."""
    cn = conexion.conectar()
    try:
        return [tuple(fila) for fila in cn.cursor().execute(sql, *parametros).fetchall()]
    finally:
        cn.close()


def comprobar(condicion, mensaje):
    """Detener la prueba si el resultado real difiere del esperado."""
    if not condicion:
        raise AssertionError(mensaje)


def mostrar_filas(titulo, filas):
    """Mostrar valores legibles, por ejemplo 85.00 en lugar de Decimal('85.00')."""
    print(titulo)
    for fila in filas:
        print(" | ".join(str(valor) for valor in fila))


def pausa(sin_pausas):
    if not sin_pausas and sys.stdin.isatty():
        input("\nTome la captura. Presione Enter para continuar...")


def estado():
    """Fotografía del estado para demostrar que ROLLBACK revierte todo."""
    conteos = consultar("""
        SELECT (SELECT COUNT(*) FROM Ventas),
               (SELECT COUNT(*) FROM DetalleVenta),
               (SELECT COUNT(*) FROM Bitacora)
    """)[0]
    inventario = consultar("SELECT IdProducto,Existencia FROM Productos ORDER BY IdProducto")
    return conteos, inventario


def rechazo(id_cliente, lineas):
    """Intentar una venta inválida y comparar SQL antes y después."""
    antes = estado()
    try:
        servicios.registrar_venta(id_cliente, lineas)
    except ValueError as error:
        print("Python rechazó la venta:", error)
    else:
        raise AssertionError("La venta debía rechazarse.")
    despues = estado()
    print("SQL antes   (ventas, detalles, eventos):", antes[0])
    print("SQL después (ventas, detalles, eventos):", despues[0])
    comprobar(antes == despues, "Cambió el inventario o se guardaron filas de la venta fallida.")
    print("SQL confirma que todas las existencias siguen iguales.")


def comprador(cliente, producto, barrera, resultados):
    """Cada proceso espera al otro y compra con su propia conexión."""
    try:
        barrera.wait(timeout=20)
        venta, total = servicios.registrar_venta(cliente, [(producto, 4)])
        resultados.put((os.getpid(), "CONFIRMADA", f"Venta {venta}, total {total:.2f}"))
    except ValueError as error:
        resultados.put((os.getpid(), "RECHAZADA", str(error)))
    except Exception as error:
        resultados.put((os.getpid(), "ERROR", str(error)))


def concurrencia(cliente, producto):
    """Dos procesos Python intentan comprar las mismas últimas unidades."""
    contexto = mp.get_context("spawn")
    barrera = contexto.Barrier(2)
    resultados = contexto.Queue()
    procesos = [
        contexto.Process(target=comprador, args=(cliente, producto, barrera, resultados))
        for _ in range(2)
    ]
    try:
        for proceso in procesos:
            proceso.start()
        respuestas = [resultados.get(timeout=45) for _ in procesos]
        for pid, resultado, detalle in respuestas:
            print(f"Proceso Python {pid}: {resultado}. {detalle}")
        comprobar(sorted(r[1] for r in respuestas) == ["CONFIRMADA", "RECHAZADA"],
                   "Se esperaba exactamente una compra confirmada y otra rechazada.")
    finally:
        # Evita dejar procesos abiertos si una conexión falla o se interrumpe la prueba.
        for proceso in procesos:
            if proceso.pid is not None:
                proceso.join(timeout=5)
                if proceso.is_alive():
                    proceso.terminate()
                    proceso.join()
        resultados.close()
    stock = consultar("SELECT Existencia FROM Productos WHERE IdProducto=?", (producto,))[0][0]
    ventas = consultar("""
        SELECT d.IdVenta,d.Cantidad,v.Total
        FROM DetalleVenta d JOIN Ventas v ON v.IdVenta=d.IdVenta
        WHERE d.IdProducto=?
    """, (producto,))
    print("SQL - existencia final:", stock)
    mostrar_filas("SQL - venta | cantidad | total", ventas)
    comprobar(stock == 1 and len(ventas) == 1 and ventas[0][1:] == (4, Decimal("36.00")),
               "El inventario o la venta concurrente es incorrecto.")


def cargar_datos(marca):
    """Carga opcional de los mínimos del proyecto usando la lógica de ventas."""
    clientes = []
    productos = []
    for i in range(20):
        clientes.append(servicios.registrar_cliente(f"{marca} Cliente {i+1}", "carga@example.test"))
    for i in range(30):
        productos.append(servicios.registrar_producto(f"{marca} Producto {i+1}", "100.00", 100))
    for i in range(50):
        lineas = [(productos[i % 30], 1)]
        if i < 10:
            lineas.append((productos[(i + 1) % 30], 2))
        servicios.registrar_venta(clientes[i % 20], lineas)
    print("Carga terminada: 20 clientes, 30 productos y 50 ventas; 10 con varios productos.")


def ejecutar(cargar=False, sin_pausas=False):
    print("Servidor y base:", consultar("SELECT @@SERVERNAME,DB_NAME()")[0])
    marca = datetime.now().strftime("Prueba %Y%m%d-%H%M%S-%f")
    if cargar:
        cargar_datos(marca)
        pausa(sin_pausas)

    # Datos nuevos en cada ejecución: las pruebas siempre parten del mismo stock.
    cliente = servicios.registrar_cliente(f"{marca} Cliente", "prueba@example.test")
    a = servicios.registrar_producto(f"{marca} A", "12.50", 10)
    b = servicios.registrar_producto(f"{marca} B", "20.00", 10)
    escaso = servicios.registrar_producto(f"{marca} Escaso", "10.00", 1)
    compartido = servicios.registrar_producto(f"{marca} Concurrente", "9.00", 5)
    print(f"Datos de prueba: cliente {cliente}; productos A={a}, B={b}, escaso={escaso}, concurrente={compartido}.")

    print("\n1. VENTA CORRECTA\nEsperado: total 85.00, dos líneas, stock A=8 y B=7, un evento.")
    venta, total = servicios.registrar_venta(cliente, [(a, 2), (b, 3)])
    verificacion = consultar("""
        SELECT v.Total, SUM(d.Cantidad*d.PrecioUnitario), COUNT(*)
        FROM Ventas v JOIN DetalleVenta d ON d.IdVenta=v.IdVenta
        WHERE v.IdVenta=? GROUP BY v.Total
    """, (venta,))
    stock = consultar("SELECT IdProducto,Existencia FROM Productos WHERE IdProducto IN (?,?) ORDER BY IdProducto", (a, b))
    eventos = consultar("SELECT Operacion,IdVenta FROM Bitacora WHERE IdVenta=?", (venta,))
    print(f"Python: venta {venta} confirmada por {total:.2f}.")
    mostrar_filas("SQL - total guardado | suma de detalles | líneas", verificacion)
    mostrar_filas("SQL - producto | existencia", stock)
    mostrar_filas("SQL - operación | venta", eventos)
    comprobar(total == Decimal("85.00") and verificacion == [(total, total, 2)]
               and stock == [(a, 8), (b, 7)] and eventos == [("VENTA_CONFIRMADA", venta)],
               "La venta correcta no coincide con lo esperado.")
    print("APROBADA")
    pausa(sin_pausas)

    print("\n2. EXISTENCIA INSUFICIENTE\nEsperado: rechazar 2 unidades cuando hay 1 y revertir toda la venta.")
    rechazo(cliente, [(escaso, 2)])
    print("APROBADA")
    pausa(sin_pausas)

    print("\n3. FALLA PARCIAL\nEsperado: revertir el descuento de A cuando falla el segundo producto.")
    # A tiene menor ID: servicios lo procesa antes que el producto escaso.
    rechazo(cliente, [(a, 1), (escaso, 2)])
    print("APROBADA")
    pausa(sin_pausas)

    print("\n4. DATOS INVÁLIDOS\nEsperado: rechazar cantidad negativa y cliente inexistente.")
    rechazo(cliente, [(a, -1)])
    inexistente = consultar("SELECT MAX(IdCliente)+1 FROM Clientes")[0][0]
    print("ID de cliente inexistente utilizado:", inexistente)
    rechazo(inexistente, [(a, 1)])
    print("APROBADA")
    pausa(sin_pausas)

    print("\n5. CONCURRENCIA\nEsperado: de dos compras de 4 unidades, confirmar una y dejar stock 1.")
    concurrencia(cliente, compartido)
    print("APROBADA")
    pausa(sin_pausas)

    print("\n6. CONSULTA COMPLETA\nEsperado: Python y SQL muestran el mismo encabezado, detalle y total.")
    encabezado, detalles = servicios.consultar_venta(venta)
    encabezado_sql = consultar("""
        SELECT v.IdVenta,v.Fecha,v.IdCliente,c.Nombre,v.Total
        FROM Ventas v JOIN Clientes c ON c.IdCliente=v.IdCliente WHERE v.IdVenta=?
    """, (venta,))[0]
    detalles_sql = consultar("""
        SELECT d.IdProducto,p.Nombre,d.Cantidad,d.PrecioUnitario,d.Cantidad*d.PrecioUnitario
        FROM DetalleVenta d JOIN Productos p ON p.IdProducto=d.IdProducto
        WHERE d.IdVenta=? ORDER BY d.IdProducto
    """, (venta,))
    mostrar_filas("Encabezado Python - venta | fecha | cliente | nombre | total", [encabezado])
    mostrar_filas("Encabezado SQL - venta | fecha | cliente | nombre | total", [encabezado_sql])
    mostrar_filas("Detalle Python - producto | nombre | cantidad | precio | subtotal", detalles)
    mostrar_filas("Detalle SQL - producto | nombre | cantidad | precio | subtotal", detalles_sql)
    comprobar(tuple(encabezado) == encabezado_sql and [tuple(f) for f in detalles] == detalles_sql,
               "La consulta de Python difiere de SQL.")
    print("APROBADA")
    pausa(sin_pausas)
    print("\nLas seis pruebas aprobaron. Para recuperación ejecute respaldo_restauracion.py.")
    print(f"Puede usar la venta {venta} al comprobar la base restaurada.")


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--cargar", action="store_true")
    argumentos.add_argument("--sin-pausas", action="store_true")
    opciones = argumentos.parse_args()
    try:
        ejecutar(opciones.cargar, opciones.sin_pausas)
    except Exception as error:
        print(f"PRUEBA DETENIDA: {type(error).__name__}: {error}")
        sys.exit(1)

