USE VentasInventario;
GO

-- 1. Clientes registrados
SELECT IdCliente, Nombre, Correo, Activo
FROM dbo.Clientes
ORDER BY IdCliente;

-- 2. Productos y existencias actuales
SELECT IdProducto, Nombre, Precio, Existencia, Activo
FROM dbo.Productos
ORDER BY IdProducto;

-- 3. Encabezados de las ventas
SELECT IdVenta, Fecha, IdCliente, Total
FROM dbo.Ventas
ORDER BY IdVenta;

-- 4. Productos incluidos en cada venta
-- Subtotal se calcula para mostrarlo.
SELECT IdVenta, IdProducto, Cantidad, PrecioUnitario,
       Cantidad * PrecioUnitario AS Subtotal
FROM dbo.DetalleVenta
ORDER BY IdVenta, IdProducto;

-- 5. Eventos registrados
SELECT IdEvento, Fecha, Operacion, Descripcion, IdVenta
FROM dbo.Bitacora
ORDER BY IdEvento;
--Para comparar cuántos registros hay antes y después de una prueba

SELECT 'Clientes' AS Tabla, COUNT(*) AS Cantidad
FROM dbo.Clientes
UNION ALL
SELECT 'Productos', COUNT(*) FROM dbo.Productos
UNION ALL
SELECT 'Ventas', COUNT(*) FROM dbo.Ventas
UNION ALL
SELECT 'DetalleVenta', COUNT(*) FROM dbo.DetalleVenta
UNION ALL
SELECT 'Bitacora', COUNT(*) FROM dbo.Bitacora;


-- Valores comprobados para la ejecución Prueba 20261201-191108-369486.
-- Cliente 21, productos 31/32/33/34 y venta correcta 51.
-- Estas consultas solo leen datos. Ejecutar cada sección para tomar capturas.

-- 1. VENTA CORRECTA
-- Esperado: total 85.00, total calculado 85.00 y 2 líneas.
SELECT v.IdVenta, v.IdCliente, v.Total,
       SUM(d.Cantidad * d.PrecioUnitario) AS TotalCalculado,
       COUNT(*) AS Lineas
FROM dbo.Ventas v
JOIN dbo.DetalleVenta d ON d.IdVenta = v.IdVenta
WHERE v.IdVenta = 51 AND v.IdCliente = 21
GROUP BY v.IdVenta, v.IdCliente, v.Total;

-- Esperado: producto 31 con 8 unidades; producto 32 con 7.
SELECT IdProducto, Nombre, Existencia
FROM dbo.Productos
WHERE IdProducto IN (31, 32)
ORDER BY IdProducto;

SELECT IdEvento, Fecha, Operacion, IdVenta
FROM dbo.Bitacora
WHERE IdVenta = 51;
GO

-- 2. EXISTENCIA INSUFICIENTE
-- Esperado: el producto 33 conserva 1 unidad y no tiene detalles de venta.
SELECT IdProducto, Nombre, Existencia
FROM dbo.Productos
WHERE IdProducto = 33;

SELECT IdVenta, IdProducto, Cantidad
FROM dbo.DetalleVenta
WHERE IdProducto = 33;
GO

-- 3. FALLA PARCIAL
-- Esperado: el producto 31 conserva 8 unidades; el producto 33 conserva 1.
SELECT IdProducto, Nombre, Existencia
FROM dbo.Productos
WHERE IdProducto IN (31, 33)
ORDER BY IdProducto;

-- Debe aparecer solo la línea previa de la venta 51: producto 31, cantidad 2.
SELECT IdVenta, IdProducto, Cantidad, PrecioUnitario
FROM dbo.DetalleVenta
WHERE IdProducto IN (31, 33)
ORDER BY IdVenta, IdProducto;
GO

-- 4. DATOS INVÁLIDOS
-- Esperado: el cliente 22 no existe y no hay cantidades inválidas.
SELECT IdCliente, Nombre FROM dbo.Clientes WHERE IdCliente = 22;

SELECT IdVenta, IdProducto, Cantidad
FROM dbo.DetalleVenta
WHERE Cantidad <= 0;
GO

-- CONTEOS DEL CLIENTE DE PRUEBAS
-- Capture antes y después de una venta fallida: deben permanecer iguales.
-- Antes de concurrencia: 1 venta, 2 detalles, 1 evento.
-- Después de concurrencia exitosa: 2 ventas, 3 detalles, 2 eventos.
SELECT
    (SELECT COUNT(*) FROM dbo.Ventas WHERE IdCliente = 21) AS Ventas,
    (SELECT COUNT(*) FROM dbo.DetalleVenta d
     JOIN dbo.Ventas v ON v.IdVenta = d.IdVenta
     WHERE v.IdCliente = 21) AS Detalles,
    (SELECT COUNT(*) FROM dbo.Bitacora b
     JOIN dbo.Ventas v ON v.IdVenta = b.IdVenta
     WHERE v.IdCliente = 21) AS Eventos;
GO

-- 5. CONCURRENCIA
-- Inicialmente hay 5 unidades. Tras las dos compras de 4, debe quedar 1.
SELECT IdProducto, Nombre, Existencia
FROM dbo.Productos
WHERE IdProducto = 34;

-- Tras la prueba debe aparecer una sola venta, con cantidad 4 y total 36.00.
SELECT d.IdVenta, d.Cantidad, v.Total
FROM dbo.DetalleVenta d
JOIN dbo.Ventas v ON v.IdVenta = d.IdVenta
WHERE d.IdProducto = 34;
GO

-- 6. CONSULTA COMPLETA
SELECT v.IdVenta, v.Fecha, v.IdCliente, c.Nombre, v.Total
FROM dbo.Ventas v
JOIN dbo.Clientes c ON c.IdCliente = v.IdCliente
WHERE v.IdVenta = 51;

SELECT d.IdProducto, p.Nombre, d.Cantidad, d.PrecioUnitario,
       d.Cantidad * d.PrecioUnitario AS Subtotal
FROM dbo.DetalleVenta d
JOIN dbo.Productos p ON p.IdProducto = d.IdProducto
WHERE d.IdVenta = 51
ORDER BY d.IdProducto;
GO

-- 7. RECUPERACIÓN
-- Al preparar este archivo no existía una copia restaurada de esta ejecución.
-- Ejecute respaldo_restauracion.py después de completar las seis pruebas.
-- El SQL de recuperación se guarda en recuperacion_FECHA_HORA/instrucciones.sql.
-- La base VentasInventario_Restaurada_F3_20261118 es una copia histórica.
