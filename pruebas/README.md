# Pruebas guiadas en la terminal

Los scripts se simplificaron para la demostración y defensa del proyecto. Cada prueba explica lo esperado, muestra los valores obtenidos desde Python y SQL y se pausa para tomar una captura. Al detectar un resultado incorrecto, termina con `PRUEBA DETENIDA`.

## Ejecutar las seis primeras pruebas

Desde la carpeta pruebas, usando el Python que tiene instaladas las dependencias de aplicacion, ejecute lo siguiente.

```powershell
python ejecutar_pruebas.py
```

El recorrido es venta correcta, existencia insuficiente, falla parcial, datos inválidos, concurrencia y consulta completa. Al terminar cada prueba, capture la terminal con Windows + Shift + S y presione Enter para continuar. La salida permanece en el historial de la terminal.

Cada ejecución agrega **1 cliente, 4 productos y 2 ventas confirmadas**. Los datos nuevos incluyen fecha y hora en el nombre y empiezan con las existencias necesarias para las pruebas. Se utiliza la base de `aplicacion/config.ini` o la indicada por `VENTAS_CONFIG`. La terminal muestra el servidor y la base al comenzar. Las ventas confirmadas quedan guardadas y los intentos fallidos pueden consumir valores IDENTITY.

Si también necesita cargar los mínimos del proyecto, use lo siguiente. Esta opción agrega otros 20 clientes, 30 productos y 50 ventas, incluyendo 10 con varios productos.

```powershell
python ejecutar_pruebas.py --cargar
```

Para guardar una transcripción sin pausas, use lo siguiente. Cambie el nombre del archivo para conservar ejecuciones anteriores.

```powershell
python ejecutar_pruebas.py --sin-pausas 2>&1 | Tee-Object ejecucion_nueva.txt
```

Las comparaciones de estado deben ejecutarse sin otras personas modificando la base durante la demostración. La prueba de concurrencia crea sus propios dos procesos Python, sincronizados mediante una barrera.

## Ejecutar respaldo y restauración

```powershell
python respaldo_restauracion.py
```

El script toma la base configurada, respalda con COPY_ONLY y CHECKSUM, verifica el archivo y restaura en una base nueva cuyo nombre incluye la fecha y hora. Compara las cinco tablas en ambos sentidos y consulta una venta desde Python conectado a la copia. Por defecto utiliza la última venta. Para elegir una, indique su ID.

```powershell
python respaldo_restauracion.py --venta 54
```

También admite `--sin-pausas`. Necesita permisos para respaldar y restaurar en SQL Server. Las pausas permiten capturar el respaldo, la comparación SQL y la consulta desde Python. Al terminar se crea una carpeta `recuperacion_FECHA_HORA` con las instrucciones SQL y la configuración de la copia. En un servidor local accesible se copia también el archivo como `respaldo.bak`; si el servidor es remoto, se indica la ruta donde obtenerlo. La base restaurada queda disponible.

Para abrir el menú sobre esa copia, seleccione su archivo de configuración.

```powershell
$env:VENTAS_CONFIG = (Resolve-Path recuperacion_FECHA_HORA/config.restaurada.ini).Path
python ../aplicacion/main.py
Remove-Item Env:VENTAS_CONFIG
```

## Cómo explicar el código

| Parte | Qué hace y por qué |
|---|---|
| `consultar` | Ejecuta una consulta SQL y cierra su conexión. |
| `comprobar` | Detiene la prueba si lo obtenido difiere de lo esperado. |
| `estado` | Lee ventas, detalles, eventos y existencias para comparar antes y después. |
| `rechazo` | Intenta una venta inválida y comprueba que el ROLLBACK conservó el estado. |
| `comprador` y `concurrencia` | Abren dos procesos Python; la barrera espera a ambos antes de intentar comprar. |
| `ejecutar` | Presenta las seis pruebas en orden usando la misma función de ventas del menú. |

En recuperación, `autocommit=True` permite ejecutar BACKUP y RESTORE fuera de una transacción. `MOVE` indica dónde crear los archivos de la copia. `EXCEPT` encuentra filas diferentes entre las bases; se consulta en ambos sentidos para detectar filas faltantes y sobrantes. La variable `VENTAS_CONFIG` permite que la aplicación consulte la copia restaurada.

## Evidencias históricas entregadas

El PDF, las capturas, `resultados.json`, las transcripciones y `verificacion.sql` corresponden a la ejecución del **18 de noviembre de 2026**. Documentan 23 clientes, 38 productos, 53 ventas y 12 ventas con varios productos. Sus IDs y conteos son propios de aquella ejecución. Las capturas antiguas muestran el visor de resultados usado entonces.

Los scripts simplificados muestran directamente los resultados en la terminal y funcionan sin leer ni sobrescribir ese JSON. Las nuevas capturas deben usar los IDs y valores de la nueva ejecución. El respaldo histórico `VentasInventario_F3_20261118.bak` y `restauracion_ejecutada.sql` conservan la recuperación realizada ese día sobre SQL Server 2025. `config.restaurada.ini` corresponde a la copia histórica `VentasInventario_Restaurada_F3_20261118`.

## Validación de esta versión

Se verificaron la carga opcional y las seis pruebas en una base temporal independiente. También se comprobó el nuevo proceso de respaldo, restauración y consulta en esa base. Las bases temporales de validación se eliminaron al terminar. Para una nueva demostración, los scripts trabajan sobre la base que usted configure.
