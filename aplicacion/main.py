"""Menú de consola con carrito y validación de entradas."""
from datetime import date
from decimal import Decimal
import pyodbc
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box
import servicios

consola = Console()


class Cancelar(Exception):
    """Volver al menú sin guardar."""


def mensaje(texto, estilo="yellow"):
    consola.print(texto, style=estilo, markup=False)


def leer(etiqueta, validar):
    while True:
        entrada = input(f"{etiqueta} (C para cancelar): ").strip()
        if entrada.upper() == "C":
            raise Cancelar()
        try:
            return validar(entrada)
        except (ValueError, OverflowError) as error:
            mensaje(f"Dato inválido. {error}", "red")


def numero(etiqueta, minimo=1):
    def validar(valor):
        try:
            valor = int(valor)
        except ValueError:
            raise ValueError("Ingrese un número entero.") from None
        return servicios.entero(valor, etiqueta, minimo)
    return leer(etiqueta, validar)


def opcion(etiqueta, opciones):
    while True:
        valor = input(f"{etiqueta} [{'/'.join(opciones)}]: ").strip().upper()
        if valor in opciones:
            return valor
        mensaje("Seleccione una de las opciones indicadas.", "red")


def mostrar(columnas, filas, titulo=None):
    tabla = Table(title=titulo, box=box.ROUNDED, header_style="bold cyan")
    for columna in columnas:
        tabla.add_column(columna, overflow="fold")
    for fila in filas:
        # Text evita interpretar como formato los nombres ingresados.
        tabla.add_row(*(Text(str(valor)) for valor in fila))
    consola.print(tabla)
    if not filas:
        mensaje("Sin resultados.")


def tabla_productos(filas):
    mostrar(["ID", "Producto", "Precio", "Existencia", "Estado"],
            [(p[0], p[1], f"{p[2]:,.2f}", p[3],
              "Activo" if p[4] else "Inactivo") for p in filas], "Productos")


def clientes():
    accion = opcion("Clientes · 1 Registrar · 2 Consultar · 0 Volver", ["1", "2", "0"])
    if accion == "1":
        nombre = leer("Nombre", lambda v: servicios.texto(v, "Nombre", 150))
        correo = leer("Correo", lambda v: servicios.texto(v, "Correo", 254))
        identificador = servicios.registrar_cliente(nombre, correo)
        mensaje(f"Cliente registrado con ID {identificador}.", "green")
    elif accion == "2":
        mostrar(["ID", "Nombre", "Correo", "Estado"],
                [(c[0], c[1], c[2], "Activo" if c[3] else "Inactivo")
                 for c in servicios.consultar_clientes()], "Clientes")


def productos():
    accion = opcion("Productos · 1 Registrar · 2 Consultar · 0 Volver", ["1", "2", "0"])
    if accion == "1":
        nombre = leer("Nombre", lambda v: servicios.texto(v, "Nombre", 150))
        precio = leer("Precio con punto decimal", servicios.importe)
        existencia = numero("Existencia", 0)
        identificador = servicios.registrar_producto(nombre, precio, existencia)
        mensaje(f"Producto registrado con ID {identificador}.", "green")
    elif accion == "2":
        tabla_productos(servicios.consultar_productos())


def elegir(etiqueta, registros):
    while True:
        identificador = numero(etiqueta)
        if identificador in registros:
            return identificador
        mensaje("El ID no pertenece a la lista mostrada.", "red")


def mostrar_carrito(carrito, catalogo, cliente):
    filas = []
    total = Decimal("0.00")
    for identificador, cantidad in sorted(carrito.items()):
        producto = catalogo[identificador]
        subtotal = producto[2] * cantidad
        total += subtotal
        filas.append((identificador, producto[1], cantidad,
                      f"{producto[2]:,.2f}", f"{subtotal:,.2f}"))
    consola.print(Panel(Text(f"Cliente {cliente[0]} · {cliente[1]}"), title="Nueva venta"))
    mostrar(["ID", "Producto", "Cantidad", "Precio", "Subtotal"], filas, "Carrito")
    mensaje(f"TOTAL ESTIMADO  {total:,.2f}", "bold cyan")
    return total


def venta():
    activos = {c[0]: c for c in servicios.consultar_clientes() if c[3]}
    if not activos:
        mensaje("Registre un cliente activo para iniciar una venta.")
        return
    mostrar(["ID", "Cliente"], [(c[0], c[1]) for c in activos.values()], "Clientes activos")
    id_cliente = elegir("ID del cliente", activos)
    catalogo = {p[0]: p for p in servicios.consultar_productos() if p[4]}
    if not catalogo:
        mensaje("Registre un producto activo para iniciar una venta.")
        return
    tabla_productos(list(catalogo.values()))
    carrito = {}
    while True:
        mostrar_carrito(carrito, catalogo, activos[id_cliente])
        accion = opcion("A Agregar · E Eliminar · S Confirmar · C Cancelar", ["A", "E", "S", "C"])
        if accion == "C":
            raise Cancelar()
        if accion == "A":
            identificador = elegir("ID del producto", catalogo)
            cantidad = numero("Cantidad")
            acumulada = carrito.get(identificador, 0) + cantidad
            try:
                servicios.entero(acumulada, "Cantidad acumulada")
            except ValueError as error:
                mensaje(str(error), "red")
                continue
            carrito[identificador] = acumulada
            if acumulada > catalogo[identificador][3]:
                mensaje("La cantidad supera la existencia consultada. Se verificará al confirmar.")
        elif accion == "E":
            if not carrito:
                mensaje("El carrito está vacío.")
                continue
            identificador = elegir("ID del producto a eliminar", carrito)
            del carrito[identificador]
        else:
            if not carrito:
                mensaje("Agregue al menos un producto antes de confirmar.")
                continue
            actuales = {p[0]: p for p in servicios.consultar_productos()}
            invalidos = [i for i in carrito if i not in actuales or not actuales[i][4]]
            if invalidos:
                mensaje("Retire del carrito los productos inactivos o eliminados con ID "
                        + ", ".join(map(str, invalidos)), "red")
                continue
            catalogo.update(actuales)
            total = mostrar_carrito(carrito, catalogo, activos[id_cliente])
            try:
                servicios.importe(total)
            except ValueError as error:
                mensaje(str(error), "red")
                continue
            mensaje("SQL Server validará precios y existencias al guardar.")
            if opcion("¿Guardar esta compra?", ["S", "N"]) == "N":
                continue
            try:
                id_venta, total = servicios.registrar_venta(id_cliente, list(carrito.items()))
            except ValueError as error:
                mensaje(f"Venta rechazada. {error}", "red")
                mensaje("El carrito sigue disponible para corregirlo.")
                continue
            mensaje(f"Venta {id_venta} confirmada. Total {total:,.2f}.", "bold green")
            return


def detalle():
    encabezado, lineas = servicios.consultar_venta(numero("ID de la venta"))
    identificador, fecha, id_cliente, nombre, total = encabezado
    consola.print(Panel(Text(f"Fecha: {fecha}\nCliente: {id_cliente} · {nombre}"),
                        title=f"Venta {identificador}", border_style="cyan"))
    mostrar(["ID", "Producto", "Cantidad", "Precio unitario", "Subtotal"],
            [(d[0], d[1], d[2], f"{d[3]:,.2f}", f"{d[4]:,.2f}") for d in lineas])
    mensaje(f"TOTAL  {total:,.2f}", "bold green")


def bajos():
    filas = servicios.productos_bajos(numero("Existencia máxima a consultar", 0))
    mostrar(["ID", "Producto", "Precio", "Existencia"],
            [(p[0], p[1], f"{p[2]:,.2f}", p[3]) for p in filas], "Existencia baja")


def fechas():
    inicio = leer("Desde (AAAA-MM-DD)", date.fromisoformat)
    while True:
        fin = leer("Hasta (AAAA-MM-DD), inclusive", date.fromisoformat)
        if inicio <= fin < date.max:
            break
        mensaje("La fecha final debe ser igual o posterior al inicio y anterior a 9999-12-31.", "red")
    mostrar(["Venta", "Fecha", "Cliente", "Total"],
            [(v[0], v[1], v[2], f"{v[3]:,.2f}")
             for v in servicios.ventas_por_fechas(inicio, fin)], "Ventas por fechas")


def main():
    opciones = {"1": clientes, "2": productos, "3": venta,
                "4": detalle, "5": bajos, "6": fechas}
    while True:
        consola.print(Panel(
            "1  Clientes\n2  Productos\n3  Registrar venta\n4  Consultar venta\n"
            "5  Existencia baja\n6  Ventas por fechas\n0  Salir",
            title="Ventas e inventario", border_style="cyan"))
        try:
            seleccion = opcion("Opción", ["1", "2", "3", "4", "5", "6", "0"])
            if seleccion == "0":
                mensaje("Sesión finalizada.", "cyan")
                return
            opciones[seleccion]()
        except Cancelar:
            mensaje("Operación cancelada.")
        except ValueError as error:
            mensaje(f"No se completó la operación. {error}", "red")
        except pyodbc.Error as error:
            mensaje(f"Error de SQL Server u ODBC ({error.args[0]}).", "red")
            mensaje("Revise la conexión. Si se perdió al confirmar, consulte las ventas antes de repetir la compra.")
        except (KeyboardInterrupt, EOFError):
            mensaje("\nSesión finalizada.", "cyan")
            return


if __name__ == "__main__":
    main()

