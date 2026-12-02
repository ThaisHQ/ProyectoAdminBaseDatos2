# Sistema de ventas e inventario · Fase 2

Aplicación de consola en Python para el esquema actualizado de la fase 1.

Se incluye config.ini preparado para localhost, autenticación Windows y ODBC Driver 18, con aceptación del certificado local de laboratorio. Ajuste estos valores si utiliza otra instancia. La plantilla config.example.ini mantiene la validación del certificado activada.

## Instalación

Se requiere Python 3.10 o posterior, una instancia accesible de SQL Server y Microsoft ODBC Driver 17 o 18 para SQL Server.

1. En SSMS, ejecute `../02_Crear_VentasInventario.sql` en una base nueva o sin las tablas del proyecto. Este script crea las tablas y no es una migración para un esquema ya creado. Si creó la versión anterior, incorpore la columna `Bitacora.IdVenta` y sus restricciones antes de usar la aplicación.
2. Abra PowerShell en esta carpeta y prepare el entorno.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Si necesita crear de nuevo la configuración:
# Copy-Item config.example.ini config.ini
```

3. Edite `config.ini`. En `server`, escriba el servidor que utiliza en SSMS, por ejemplo `localhost\SQLEXPRESS`. En `driver`, escriba el nombre de un controlador instalado. Mantenga `database = VentasInventario`.
4. Para autenticación de Windows, use `authentication = windows`. Para autenticación SQL, use `authentication = sql` y complete `username` y `password`. El archivo de configuración contiene las credenciales y está excluido de Git.
5. La conexión usa cifrado. Si su instancia de laboratorio utiliza un certificado autofirmado, puede establecer `trust_server_certificate = yes` para aceptar ese certificado sin validar su identidad.
6. Ejecute la aplicación.

```powershell
.\.venv\Scripts\python.exe main.py
```

## Operaciones

| Opción | Función |
|---|---|
| 1 | Registrar o consultar clientes |
| 2 | Registrar o consultar productos |
| 3 | Vender uno o varios productos |
| 4 | Mostrar encabezado, detalle y total de una venta |
| 5 | Consultar productos activos con existencia menor o igual al umbral introducido |
| 6 | Consultar ventas entre dos fechas, incluyendo ambos días completos |
| 0 | Salir |

Introduzca importes con punto decimal y hasta dos decimales. Las cantidades de venta deben ser enteros positivos. Los clientes y productos nuevos se crean activos. La consola usa Rich para mostrar tablas, estados y precios con dos decimales. Un campo inválido se vuelve a solicitar conservando los anteriores. Escriba C en un campo para cancelar la operación y volver al menú.

Para registrar una venta, seleccione un cliente de la lista y use A para agregar productos al carrito. Los productos repetidos acumulan sus cantidades. E elimina una línea completa. S actualiza los precios consultados, muestra el total estimado y solicita una segunda confirmación para guardar. N permite seguir revisando y C cancela el carrito. La vista previa no reserva inventario. SQL Server vuelve a validar los datos al confirmar, y el total final corresponde a los precios aplicados en esa transacción. Si se rechaza por falta de existencias, el carrito queda disponible para corregirlo.

Para actualizar una instalación anterior, reemplace main.py y requirements.txt por las versiones entregadas y ejecute `python -m pip install -r requirements.txt` con el mismo Python que utiliza para abrir la aplicación. Las evidencias de fase 3 documentan la interfaz y ejecución del 18 de noviembre. La mejora visual se realizó el 26 de noviembre.

## Transacción de venta

`servicios.registrar_venta(id_cliente, lineas)` recibe una lista de pares `(id_producto, cantidad)` y devuelve `(id_venta, total)` después del COMMIT. Este es el punto de entrada que debe reutilizar el programa de carga de la fase 3.

```python
from servicios import registrar_venta

id_venta, total = registrar_venta(1, [(1, 2), (2, 1)])
```

Los identificadores del ejemplo deben existir y estar activos. Cada llamada abre su propia conexión con autocommit desactivado. Primero valida las cantidades, luego comprueba cliente y productos activos dentro de la transacción para mantener esas validaciones hasta confirmar. Los productos se bloquean en orden de identificador para reducir interbloqueos. Una actualización condicionada a `Existencia >= cantidad` realiza el descuento y recupera el precio vigente. El encabezado, todos los detalles, el total y el evento `VENTA_CONFIRMADA` con su IdVenta se confirman juntos. Cualquier error provoca un intento de ROLLBACK y se cierra la conexión.

Los cálculos usan Decimal y se valida el límite de DECIMAL(18,2). Las entradas se envían mediante parámetros. Ante un error de conexión durante COMMIT, el cliente puede desconocer si la confirmación llegó al servidor. Consulte las ventas antes de volver a registrar esa compra. La aplicación no reintenta escrituras automáticamente.

## Comprobación en la instancia del curso

Registre un cliente y dos productos con existencias suficientes. Venda ambos productos, consulte la venta con la opción 4 y revise las existencias con la opción 2. Repita con una cantidad superior a la disponible y compruebe que se rechaza la operación completa.

Para probar una falla después del primer descuento, use dos productos activos: el de menor ID con existencias suficientes y el de mayor ID con existencias insuficientes. Verifique que el primero recupera sus existencias y que no se guardan el encabezado, los detalles ni el evento de la venta fallida.

Para concurrencia, prepare un producto con cinco unidades y ejecute dos instancias del menú. Intente comprar cuatro unidades desde cada instancia. Se espera una venta confirmada, otra rechazada y una unidad restante. Las evidencias SQL, los datos mínimos y el respaldo y restauración corresponden a la fase 3.

Si ya existe una base restaurada, cambie `database` en config.ini para consultarla con el mismo programa.

También puede seleccionar otro archivo de configuración mediante la variable de entorno VENTAS_CONFIG. La fase 3 incluye config.restaurada.ini para la copia recuperada. Si la variable no está definida, se utiliza config.ini de esta carpeta.

## Archivos

- `main.py` contiene el menú y la captura de entradas.
- `servicios.py` contiene los registros, consultas y la venta reutilizable.
- `conexion.py` carga la configuración y controla la conexión y la transacción.
- `config.example.ini` sirve de plantilla para la configuración local.
- `requirements.txt` declara las dependencias pyodbc y Rich.

El diseño toma como referencia el manejo de conexiones, parámetros y transacciones del laboratorio CPU/GPU, adaptado a una transacción por venta.

## Verificación realizada

Se verificó la compilación de Python y se probaron con conexión simulada la agrupación de productos, los totales, la bitácora, COMMIT, ROLLBACK parcial, el cierre de conexión y el rechazo de entradas inválidas. Con pyodbc 5.5.0 y SQL Server local se comprobaron registros, una venta con dos productos, su consulta, existencias, bitácora y reversión ante insuficiencia del segundo producto. Los datos de esta comprobación se revirtieron al finalizar; puede haber saltos en los identificadores IDENTITY. La fase 3 completó la confirmación persistente, la concurrencia entre dos procesos y la recuperación. Consulte su informe para ver las evidencias.
