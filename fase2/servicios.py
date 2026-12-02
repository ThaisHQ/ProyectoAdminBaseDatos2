"""Operaciones reutilizables por el menú y por la futura carga de pruebas."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation

from conexion import transaccion

MAX_INT = 2147483647
MAX_IMPORTE = Decimal("9999999999999999.99")


def entero(valor, nombre, minimo=1):
    if type(valor) is not int or not minimo <= valor <= MAX_INT:
        raise ValueError(f"{nombre} debe ser un entero entre {minimo} y {MAX_INT}.")
    return valor


def importe(valor):
    try:
        numero = Decimal(str(valor))
        if not numero.is_finite() or not 0 <= numero <= MAX_IMPORTE:
            raise ValueError("Importe fuera del rango permitido.")
        if numero != numero.quantize(Decimal("0.01")):
            raise ValueError("El importe admite como máximo dos decimales.")
        return numero.quantize(Decimal("0.01"))
    except InvalidOperation as error:
        raise ValueError("Ingrese un importe válido, usando punto decimal.") from error


def texto(valor, nombre, longitud):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{nombre} es obligatorio.")
    valor = valor.strip()
    if len(valor.encode("utf-16-le")) // 2 > longitud:
        raise ValueError(f"{nombre} supera la longitud de {longitud}.")
    return valor


def registrar_cliente(nombre, correo):
    nombre = texto(nombre, "Nombre", 150)
    correo = texto(correo, "Correo", 254)
    with transaccion() as cursor:
        identificador = cursor.execute(
            "INSERT dbo.Clientes (Nombre, Correo) OUTPUT inserted.IdCliente VALUES (?, ?)",
            nombre, correo).fetchone()[0]
    return identificador


def registrar_producto(nombre, precio, existencia):
    nombre = texto(nombre, "Nombre", 150)
    precio = importe(precio)
    entero(existencia, "Existencia", 0)
    with transaccion() as cursor:
        identificador = cursor.execute(
            "INSERT dbo.Productos (Nombre, Precio, Existencia) "
            "OUTPUT inserted.IdProducto VALUES (?, ?, ?)",
            nombre, precio, existencia).fetchone()[0]
    return identificador


def consultar_clientes():
    with transaccion() as cursor:
        return cursor.execute(
            "SELECT IdCliente, Nombre, Correo, Activo FROM dbo.Clientes ORDER BY IdCliente"
        ).fetchall()


def consultar_productos():
    with transaccion() as cursor:
        return cursor.execute(
            "SELECT IdProducto, Nombre, Precio, Existencia, Activo "
            "FROM dbo.Productos ORDER BY IdProducto").fetchall()


def registrar_venta(id_cliente, lineas):
    """lineas contiene pares (id_producto, cantidad). Devuelve (id_venta, total).

    Reúne productos repetidos y los procesa por ID para reducir interbloqueos.
    Cada llamada utiliza una conexión independiente y una sola transacción.
    """
    entero(id_cliente, "Cliente")
    cantidades = {}
    for id_producto, cantidad in lineas:
        entero(id_producto, "Producto")
        entero(cantidad, "Cantidad")
        cantidades[id_producto] = cantidades.get(id_producto, 0) + cantidad
        entero(cantidades[id_producto], "Cantidad acumulada")
    if not cantidades:
        raise ValueError("La venta requiere al menos un producto.")

    with transaccion() as cursor:
        # Conservar el estado activo mientras se completa la venta.
        cliente = cursor.execute(
            "SELECT IdCliente FROM dbo.Clientes WITH (HOLDLOCK) "
            "WHERE IdCliente = ? AND Activo = 1", id_cliente).fetchone()
        if cliente is None:
            raise ValueError("El cliente no existe o está inactivo.")
        for id_producto in sorted(cantidades):
            producto = cursor.execute(
                "SELECT IdProducto FROM dbo.Productos WITH (UPDLOCK, HOLDLOCK) "
                "WHERE IdProducto = ? AND Activo = 1", id_producto).fetchone()
            if producto is None:
                raise ValueError(f"El producto {id_producto} no existe o está inactivo.")

        id_venta = cursor.execute(
            "INSERT dbo.Ventas (IdCliente, Total) OUTPUT inserted.IdVenta VALUES (?, 0)",
            id_cliente).fetchone()[0]
        total = Decimal("0.00")
        for id_producto, cantidad in sorted(cantidades.items()):
            # Comprobar y descontar en una única sentencia evita la sobreventa.
            producto = cursor.execute(
                "UPDATE dbo.Productos SET Existencia = Existencia - ? "
                "OUTPUT inserted.Precio "
                "WHERE IdProducto = ? AND Activo = 1 AND Existencia >= ?",
                cantidad, id_producto, cantidad).fetchone()
            if producto is None:
                raise ValueError(f"Existencia insuficiente para el producto {id_producto}.")
            precio = producto[0]
            total = importe(total + precio * cantidad)
            cursor.execute(
                "INSERT dbo.DetalleVenta (IdVenta, IdProducto, Cantidad, PrecioUnitario) "
                "VALUES (?, ?, ?, ?)", id_venta, id_producto, cantidad, precio)
        cursor.execute("UPDATE dbo.Ventas SET Total = ? WHERE IdVenta = ?", total, id_venta)
        cursor.execute(
            "INSERT dbo.Bitacora (Operacion, Descripcion, IdVenta) VALUES (?, ?, ?)",
            "VENTA_CONFIRMADA", f"Venta {id_venta} confirmada. Total {total:.2f}.", id_venta)
    return id_venta, total


def consultar_venta(id_venta):
    entero(id_venta, "Venta")
    with transaccion() as cursor:
        cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;")
        encabezado = cursor.execute(
            "SELECT v.IdVenta, v.Fecha, v.IdCliente, c.Nombre, v.Total "
            "FROM dbo.Ventas v JOIN dbo.Clientes c ON c.IdCliente = v.IdCliente "
            "WHERE v.IdVenta = ?", id_venta).fetchone()
        if encabezado is None:
            raise ValueError("La venta no existe.")
        detalles = cursor.execute(
            "SELECT d.IdProducto, p.Nombre, d.Cantidad, d.PrecioUnitario, "
            "d.Cantidad * d.PrecioUnitario AS Subtotal "
            "FROM dbo.DetalleVenta d JOIN dbo.Productos p ON p.IdProducto = d.IdProducto "
            "WHERE d.IdVenta = ? ORDER BY d.IdProducto", id_venta).fetchall()
    return encabezado, detalles


def productos_bajos(umbral):
    entero(umbral, "Umbral", 0)
    with transaccion() as cursor:
        return cursor.execute(
            "SELECT IdProducto, Nombre, Precio, Existencia FROM dbo.Productos "
            "WHERE Activo = 1 AND Existencia <= ? ORDER BY Existencia, IdProducto",
            umbral).fetchall()


def ventas_por_fechas(inicio, fin):
    if type(inicio) is not date or type(fin) is not date or inicio > fin:
        raise ValueError("Ingrese fechas válidas con inicio menor o igual al final.")
    if fin == date.max:
        raise ValueError("La fecha final debe ser anterior a 9999-12-31.")
    with transaccion() as cursor:
        return cursor.execute(
            "SELECT IdVenta, Fecha, IdCliente, Total FROM dbo.Ventas "
            "WHERE Fecha >= ? AND Fecha < ? ORDER BY Fecha, IdVenta",
            datetime.combine(inicio, time.min),
            datetime.combine(fin + timedelta(days=1), time.min)).fetchall()
