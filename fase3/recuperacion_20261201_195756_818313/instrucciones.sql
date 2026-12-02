BACKUP DATABASE [VentasInventario] TO DISK=N'C:\Program Files\Microsoft SQL Server\MSSQL17.MSSQLSERVER\MSSQL\Backup\Ventas_Restaurada_20261201_195756_818313.bak' WITH COPY_ONLY,CHECKSUM;
GO
RESTORE VERIFYONLY FROM DISK=N'C:\Program Files\Microsoft SQL Server\MSSQL17.MSSQLSERVER\MSSQL\Backup\Ventas_Restaurada_20261201_195756_818313.bak' WITH CHECKSUM;
GO
RESTORE DATABASE [Ventas_Restaurada_20261201_195756_818313] FROM DISK=N'C:\Program Files\Microsoft SQL Server\MSSQL17.MSSQLSERVER\MSSQL\Backup\Ventas_Restaurada_20261201_195756_818313.bak' WITH MOVE N'VentasInventario' TO N'C:\Program Files\Microsoft SQL Server\MSSQL17.MSSQLSERVER\MSSQL\DATA\Ventas_Restaurada_20261201_195756_818313_0.mdf', MOVE N'VentasInventario_log' TO N'C:\Program Files\Microsoft SQL Server\MSSQL17.MSSQLSERVER\MSSQL\DATA\Ventas_Restaurada_20261201_195756_818313_1.ldf',RECOVERY,CHECKSUM;
GO
SELECT COUNT(*) FROM (SELECT * FROM [VentasInventario].dbo.Clientes EXCEPT SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.Clientes) diferencias
GO
SELECT COUNT(*) FROM (SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.Clientes EXCEPT SELECT * FROM [VentasInventario].dbo.Clientes) diferencias
GO
SELECT COUNT(*) FROM (SELECT * FROM [VentasInventario].dbo.Productos EXCEPT SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.Productos) diferencias
GO
SELECT COUNT(*) FROM (SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.Productos EXCEPT SELECT * FROM [VentasInventario].dbo.Productos) diferencias
GO
SELECT COUNT(*) FROM (SELECT * FROM [VentasInventario].dbo.Ventas EXCEPT SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.Ventas) diferencias
GO
SELECT COUNT(*) FROM (SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.Ventas EXCEPT SELECT * FROM [VentasInventario].dbo.Ventas) diferencias
GO
SELECT COUNT(*) FROM (SELECT * FROM [VentasInventario].dbo.DetalleVenta EXCEPT SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.DetalleVenta) diferencias
GO
SELECT COUNT(*) FROM (SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.DetalleVenta EXCEPT SELECT * FROM [VentasInventario].dbo.DetalleVenta) diferencias
GO
SELECT COUNT(*) FROM (SELECT * FROM [VentasInventario].dbo.Bitacora EXCEPT SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.Bitacora) diferencias
GO
SELECT COUNT(*) FROM (SELECT * FROM [Ventas_Restaurada_20261201_195756_818313].dbo.Bitacora EXCEPT SELECT * FROM [VentasInventario].dbo.Bitacora) diferencias