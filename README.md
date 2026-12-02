# Sistema de ventas e inventario

Proyecto del curso **TI-12 Administración de Bases de Datos II**. Aplicación de consola en Python conectada a SQL Server para registrar clientes y productos, procesar ventas y comprobar la integridad de los datos mediante pruebas y recuperación de respaldos.

Una venta guarda su encabezado, sus productos, el descuento de existencias y su evento de bitácora dentro de una misma transacción. Si ocurre un error, se ejecuta ROLLBACK. La consola utiliza Rich para presentar tablas, un carrito y mensajes de resultado.

## Requisitos

- Windows y PowerShell para seguir los comandos de esta guía.
- Python 3.10 o posterior. El proyecto se probó con Python 3.13.
- Una instancia de SQL Server accesible y en ejecución.
- SQL Server Management Studio (SSMS) para ejecutar los archivos SQL.
- Microsoft ODBC Driver 18 o 17 for SQL Server instalado en Windows.
- Permisos para crear la base y utilizar sus tablas. La prueba de recuperación requiere también permisos de respaldo y restauración.

`requirements.txt` instala las bibliotecas Python `pyodbc` y `rich`. El controlador ODBC se instala por separado en Windows.

## Estructura del repositorio

```text
ProyectoAdminBaseDatos2/
├── README.md
├── 02_Crear_VentasInventario.sql
├── aplicacion/
│   ├── main.py
│   ├── servicios.py
│   ├── conexion.py
│   ├── config.example.ini
│   ├── requirements.txt
│   └── README.md
└── pruebas/
    ├── ejecutar_pruebas.py
    ├── respaldo_restauracion.py
    ├── verificacion.sql
    └── README.md
```

`config.ini` se crea localmente dentro de `aplicacion`. Las carpetas `recuperacion_FECHA_HORA` se generan al ejecutar la prueba de recuperación.

## 1. Abrir el proyecto y preparar Python

Clone o descargue el repositorio. Abra PowerShell en la carpeta `ProyectoAdminBaseDatos2`, donde se encuentra este README. **Todos los comandos siguientes se ejecutan desde esa carpeta.**

Compruebe Python y cree un entorno virtual.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\aplicacion\requirements.txt
```

Los comandos utilizan directamente el Python del entorno virtual, por lo que puede continuar sin activarlo. Si Windows reconoce Python mediante `py`, utilice `py -3 -m venv .venv` para crear el entorno.

Compruebe qué controladores ODBC están instalados.

```powershell
.\.venv\Scripts\python.exe -c "import pyodbc; print(pyodbc.drivers())"
```

Anote el nombre exacto del controlador para usarlo en la configuración.

## 2. Crear la base de datos

1. Abra SSMS y conéctese a su instancia de SQL Server.
2. Abra `02_Crear_VentasInventario.sql`.
3. Ejecute el archivo completo.
4. Actualice el Explorador de objetos y compruebe que aparece la base `VentasInventario` con sus cinco tablas.

| Tabla | Información almacenada |
|---|---|
| Clientes | Nombre, correo y estado del cliente. |
| Productos | Nombre, precio, existencias y estado del producto. |
| Ventas | Encabezado de la compra, con fecha, cliente y total. |
| DetalleVenta | Productos, cantidades y precios aplicados en cada venta. |
| Bitacora | Eventos registrados, incluida la confirmación de una venta. |

El script está pensado para la creación inicial. Si las tablas ya existen, utilice la base existente o prepare una base vacía antes de repetir la creación. El archivo no actualiza automáticamente un esquema anterior.

## 3. Configurar la conexión

La primera vez, copie la plantilla.

```powershell
Copy-Item .\aplicacion\config.example.ini .\aplicacion\config.ini
```

Abra `aplicacion/config.ini` y ajuste los valores a su equipo.

```ini
[sqlserver]
server = localhost
database = VentasInventario
driver = ODBC Driver 18 for SQL Server
authentication = windows
username =
password =
encrypt = yes
trust_server_certificate = no
```

- `server` debe coincidir con el servidor utilizado en SSMS. Una instancia con nombre puede ser `localhost\SQLEXPRESS`.
- `driver` debe coincidir con uno de los nombres devueltos por `pyodbc.drivers()`.
- Con `authentication = windows`, se utiliza la cuenta de Windows que ejecuta Python.
- Para autenticación SQL, cambie a `authentication = sql` y complete `username` y `password`.
- Si su instancia de laboratorio usa un certificado autofirmado, puede usar `trust_server_certificate = yes`. Esto mantiene el cifrado y omite la validación de identidad del certificado.

El archivo `config.ini` contiene configuración local y puede contener credenciales. Manténgalo fuera de Git. La plantilla `config.example.ini` se comparte con los campos de usuario y contraseña vacíos.

Para seleccionar la configuración principal en la terminal actual, quite cualquier selección previa de otra base.

```powershell
Remove-Item Env:VENTAS_CONFIG -ErrorAction SilentlyContinue
```

## 4. Ejecutar la aplicación

```powershell
.\.venv\Scripts\python.exe .\aplicacion\main.py
```

| Opción | Acción |
|---|---|
| 1 | Registrar o consultar clientes. |
| 2 | Registrar o consultar productos. |
| 3 | Registrar una venta. |
| 4 | Consultar una venta con sus detalles y total. |
| 5 | Consultar productos activos con existencias menores o iguales al umbral indicado. |
| 6 | Consultar ventas por fechas, incluyendo ambos días completos. |
| 0 | Salir. |

Para una compra manual, registre primero un cliente y productos con existencias. En la opción 3, seleccione el cliente y utilice las acciones del carrito.

| Tecla | Acción |
|---|---|
| A | Agregar un producto y su cantidad. Si ya está en el carrito, acumula las unidades. |
| E | Eliminar una línea completa del carrito. |
| S | Revisar los precios consultados y solicitar la confirmación final. |
| C | Cancelar la operación y regresar al menú. |

Al responder `S` a la confirmación final se intenta guardar la compra. `N` permite continuar revisando el carrito. Una cantidad inválida se vuelve a solicitar. Introduzca importes con punto decimal, como `1250.50`.

El total del carrito es estimado. Al guardar, SQL Server vuelve a comprobar disponibilidad y aplica el precio vigente dentro de la transacción. Si se rechaza una venta por existencias insuficientes, puede corregir el carrito y volver a intentarlo.

## 5. Cargar datos y ejecutar las pruebas

Para la primera ejecución sobre una base vacía, use lo siguiente.

```powershell
.\.venv\Scripts\python.exe .\pruebas\ejecutar_pruebas.py --cargar
```

La carga agrega 20 clientes, 30 productos y 50 ventas, con al menos 10 ventas de varios productos. Después, las pruebas agregan 1 cliente, 4 productos y 2 ventas confirmadas. Si parte de una base vacía y todo termina correctamente, obtiene **21 clientes, 34 productos, 52 ventas y 11 ventas con varios productos**.

Para repetir solamente las pruebas, ejecute lo siguiente.

```powershell
.\.venv\Scripts\python.exe .\pruebas\ejecutar_pruebas.py
```

Cada ejecución crea datos nuevos con fecha y hora en sus nombres. Las ventas correctas quedan guardadas. Repita `--cargar` cuando quiera agregar otra carga completa de datos.

| Prueba | Resultado esperado |
|---|---|
| Venta correcta | Dos líneas, total 85.00, stock A=8 y B=7 y un evento de confirmación. |
| Existencia insuficiente | Rechazo de la venta y conservación de existencias y conteos. |
| Falla parcial | Se revierte el descuento del primer producto cuando falla el segundo. |
| Datos inválidos | Rechazo de una cantidad negativa y de un cliente inexistente. |
| Concurrencia | Dos procesos intentan comprar 4 unidades de un producto con 5; una compra se confirma y queda 1 unidad. |
| Consulta completa | El encabezado, los detalles y el total consultados desde Python coinciden con SQL. |

Los scripts muestran lo esperado, los datos obtenidos y `APROBADA` al comprobar el resultado. Si una comprobación falla, se detienen con `PRUEBA DETENIDA`. Realice la demostración sin otros usuarios modificando la base, para que las comparaciones antes y después correspondan a las operaciones de prueba.

Los identificadores pueden tener saltos, porque SQL Server conserva el avance de IDENTITY aunque una inserción se revierta. Anote los IDs impresos por su ejecución.

## 6. Tomar evidencias y verificar en SSMS

Al terminar cada prueba, Python espera Enter. Use esa pausa para capturar la terminal con **Windows + Shift + S** y ejecutar las consultas correspondientes en SSMS.

`pruebas/verificacion.sql` contiene consultas generales de las tablas y consultas específicas de una ejecución anterior. Estas últimas utilizan cliente 21, productos 31 a 34 y venta 51. Compare esos números con los que muestra su terminal y ajuste los filtros si son diferentes.

Para demostrar un ROLLBACK, capture los conteos y existencias antes y después del intento fallido. El estado final por sí solo no conserva la fotografía del estado inicial.

Puede guardar la salida textual sin pausas. Cambie el nombre del archivo para cada ejecución que quiera conservar.

```powershell
.\.venv\Scripts\python.exe .\pruebas\ejecutar_pruebas.py --sin-pausas 2>&1 | Tee-Object .\pruebas\ejecucion_nueva.txt
```

Para incluir también la carga, agregue `--cargar` al mismo comando. El PDF de evidencias se prepara con las capturas y resultados de la ejecución realizada.

## 7. Probar el respaldo y la restauración

Con al menos una venta registrada, ejecute lo siguiente.

```powershell
.\.venv\Scripts\python.exe .\pruebas\respaldo_restauracion.py
```

El script realiza estas operaciones en orden.

1. Identifica la base configurada y selecciona la última venta para comprobarla.
2. Crea un respaldo completo con COPY_ONLY y CHECKSUM.
3. Verifica el respaldo con RESTORE VERIFYONLY.
4. Restaura una base nueva llamada `Ventas_Restaurada_FECHA_HORA`.
5. Compara las filas de las cinco tablas mediante EXCEPT en ambos sentidos.
6. Conecta Python a la copia y comprueba que la venta coincide con la original.

Para elegir una venta concreta, indique su ID. El número 51 del ejemplo debe existir en la base seleccionada.

```powershell
.\.venv\Scripts\python.exe .\pruebas\respaldo_restauracion.py --venta 51
```

También admite `--sin-pausas`. Cada ejecución deja una nueva base restaurada y una carpeta `pruebas/recuperacion_FECHA_HORA`.

| Archivo generado | Uso |
|---|---|
| `instrucciones.sql` | Sentencias de respaldo, restauración y comparación utilizadas. |
| `config.restaurada.ini` | Configuración para conectar la aplicación a la copia. |
| `respaldo.bak` | Copia del respaldo, cuando Python puede acceder al archivo del servidor local. |

SQL Server escribe el respaldo en su carpeta predeterminada, usando los permisos de su servicio. Si el servidor es remoto o Python no puede leer esa ruta, el script indica dónde obtener el archivo. Para restaurarlo en otro equipo, use una versión de SQL Server compatible con la versión que generó el respaldo y ajuste las rutas de destino de sus archivos.

## 8. Abrir el menú sobre la base restaurada

En el comando siguiente, reemplace `recuperacion_FECHA_HORA` por la carpeta exacta que mostró el script.

```powershell
$env:VENTAS_CONFIG = (Resolve-Path .\pruebas\recuperacion_FECHA_HORA\config.restaurada.ini).Path
.\.venv\Scripts\python.exe .\aplicacion\main.py
```

Seleccione la opción 4 y consulte una venta incluida en el respaldo. Para volver a la base principal, quite la variable y abra de nuevo la aplicación.

```powershell
Remove-Item Env:VENTAS_CONFIG -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe .\aplicacion\main.py
```

## Cómo está organizado el código

| Archivo | Responsabilidad |
|---|---|
| `aplicacion/main.py` | Menú, captura de datos, tablas y carrito. |
| `aplicacion/servicios.py` | Registro y consulta de datos y proceso de venta reutilizable. |
| `aplicacion/conexion.py` | Lectura de configuración, conexión, COMMIT, ROLLBACK y cierre. |
| `pruebas/ejecutar_pruebas.py` | Carga opcional y seis pruebas con comprobaciones SQL. |
| `pruebas/respaldo_restauracion.py` | Séptima prueba y generación de archivos de recuperación. |

`servicios.registrar_venta` valida las cantidades, comprueba clientes y productos activos, crea el encabezado, descuenta existencias, guarda detalles y total y registra el evento. La actualización de inventario exige existencias suficientes. Los productos se procesan por ID y se protegen dentro de la transacción. Todas las operaciones se confirman juntas.

Los importes utilizan DECIMAL en SQL y Decimal en Python. Los datos de las consultas se envían mediante parámetros. Las claves foráneas vinculan las tablas y conservan la integridad de las referencias. Los clientes y productos retirados de uso se pueden marcar con `Activo = 0`; el menú actual ofrece registro y consulta.

## Archivos que se excluyen de Git

Cree un `.gitignore` en la raíz del repositorio con este contenido. El `.gitignore` de `aplicacion` solo cubre esa carpeta y sus descendientes.

```gitignore
__pycache__/
*.py[cod]
.venv/
venv/
config.ini
config.restaurada.ini
*.bak
```

Comparta el código, las consultas SQL, las instrucciones, `requirements.txt` y la plantilla de configuración sin credenciales. El respaldo se puede entregar por separado como parte del proyecto. Revise las evidencias que decida publicar para que correspondan a la ejecución documentada.

## Problemas frecuentes

| Situación | Qué revisar |
|---|---|
| Falta `pyodbc` o `rich` | Instale requirements.txt con el mismo Python usado para ejecutar el programa. |
| No aparece un controlador ODBC | Instale el controlador de Windows y revise su nombre en config.ini. |
| No se puede conectar al servidor | Compruebe la instancia, que SQL Server esté iniciado y la autenticación utilizada en SSMS. |
| Error de certificado | Revise el certificado de la instancia y el valor trust_server_certificate para el entorno de laboratorio. |
| No se encuentra config.ini | Copie config.example.ini dentro de aplicacion y complete sus valores. |
| Se consulta otra base | Revise VENTAS_CONFIG y el campo database del archivo seleccionado. |
| El DDL indica que las tablas existen | La creación inicial ya se ejecutó. Utilice esa base o prepare una base vacía para una nueva instalación. |
| Error al respaldar o restaurar | Revise permisos de SQL Server y acceso del servicio a las rutas utilizadas. |
| Los IDs difieren de verificacion.sql | Use los IDs impresos en la ejecución actual y ajuste los filtros. |

Si la conexión se pierde durante COMMIT, consulte las ventas antes de repetir la compra, porque el cliente puede desconocer si el servidor alcanzó a confirmarla. Los scripts de prueba pueden haber guardado operaciones anteriores antes de una interrupción; consulte su salida y el estado de la base antes de repetir la carga.
