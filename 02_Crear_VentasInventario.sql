-- Ejecutar el archivo completo en SSMS con permiso para crear bases de datos.
USE master;
GO
IF DB_ID(N'VentasInventario') IS NULL
    EXEC(N'CREATE DATABASE VentasInventario');
GO
USE VentasInventario;
GO
SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;

    CREATE TABLE dbo.Clientes (
        IdCliente INT IDENTITY(1,1) NOT NULL,
        Nombre NVARCHAR(150) NOT NULL,
        Correo NVARCHAR(254) NOT NULL,
        Activo BIT NOT NULL CONSTRAINT DF_Clientes_Activo DEFAULT (1),
        CONSTRAINT PK_Clientes PRIMARY KEY (IdCliente)
    );

    CREATE TABLE dbo.Productos (
        IdProducto INT IDENTITY(1,1) NOT NULL,
        Nombre NVARCHAR(150) NOT NULL,
        Precio DECIMAL(18,2) NOT NULL,
        Existencia INT NOT NULL,
        Activo BIT NOT NULL CONSTRAINT DF_Productos_Activo DEFAULT (1),
        CONSTRAINT PK_Productos PRIMARY KEY (IdProducto),
        CONSTRAINT CK_Productos_Precio CHECK (Precio >= 0),
        CONSTRAINT CK_Productos_Existencia CHECK (Existencia >= 0)
    );

    CREATE TABLE dbo.Ventas (
        IdVenta INT IDENTITY(1,1) NOT NULL,
        Fecha DATETIME2(0) NOT NULL CONSTRAINT DF_Ventas_Fecha DEFAULT (SYSDATETIME()),
        IdCliente INT NOT NULL,
        Total DECIMAL(18,2) NOT NULL,
        CONSTRAINT PK_Ventas PRIMARY KEY (IdVenta),
        CONSTRAINT FK_Ventas_Clientes FOREIGN KEY (IdCliente) REFERENCES dbo.Clientes (IdCliente),
        CONSTRAINT CK_Ventas_Total CHECK (Total >= 0)
    );

    CREATE TABLE dbo.DetalleVenta (
        IdVenta INT NOT NULL,
        IdProducto INT NOT NULL,
        Cantidad INT NOT NULL,
        PrecioUnitario DECIMAL(18,2) NOT NULL,
        CONSTRAINT PK_DetalleVenta PRIMARY KEY (IdVenta, IdProducto),
        CONSTRAINT FK_DetalleVenta_Ventas FOREIGN KEY (IdVenta) REFERENCES dbo.Ventas (IdVenta),
        CONSTRAINT FK_DetalleVenta_Productos FOREIGN KEY (IdProducto) REFERENCES dbo.Productos (IdProducto),
        CONSTRAINT CK_DetalleVenta_Cantidad CHECK (Cantidad > 0),
        CONSTRAINT CK_DetalleVenta_PrecioUnitario CHECK (PrecioUnitario >= 0)
    );

    CREATE TABLE dbo.Bitacora (
        IdEvento INT IDENTITY(1,1) NOT NULL,
        Fecha DATETIME2(0) NOT NULL CONSTRAINT DF_Bitacora_Fecha DEFAULT (SYSDATETIME()),
        Operacion NVARCHAR(50) NOT NULL,
        Descripcion NVARCHAR(500) NOT NULL,
        IdVenta INT NULL,
        CONSTRAINT PK_Bitacora PRIMARY KEY (IdEvento),
        CONSTRAINT FK_Bitacora_Ventas FOREIGN KEY (IdVenta) REFERENCES dbo.Ventas (IdVenta),
        CONSTRAINT CK_Bitacora_VentaConfirmada CHECK (Operacion <> N'VENTA_CONFIRMADA' OR IdVenta IS NOT NULL)
    );

    CREATE INDEX IX_Ventas_IdCliente_Fecha ON dbo.Ventas (IdCliente, Fecha);
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO
