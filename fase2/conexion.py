"""Configuración externa y transacciones con una conexión por operación."""
from configparser import ConfigParser
from contextlib import contextmanager
from pathlib import Path
import os

import pyodbc


def conectar():
    ruta = Path(os.environ.get("VENTAS_CONFIG", Path(__file__).with_name("config.ini")))
    config = ConfigParser(interpolation=None)
    if not config.read(ruta, encoding="utf-8-sig"):
        raise ValueError("Copie config.example.ini a config.ini y configure su servidor.")
    if "sqlserver" not in config:
        raise ValueError("Falta la sección [sqlserver] en config.ini.")
    datos = config["sqlserver"]

    def escapar(valor):
        return "{" + valor.replace("}", "}}") + "}"

    partes = []
    for clave in ("driver", "server", "database"):
        valor = datos.get(clave, "").strip()
        if not valor:
            raise ValueError(f"Falta {clave} en config.ini.")
        partes.append(f"{clave}={escapar(valor)}")
    for clave, atributo in (("encrypt", "Encrypt"),
                            ("trust_server_certificate", "TrustServerCertificate")):
        valor = datos.get(clave, "no").lower()
        if valor not in ("yes", "no"):
            raise ValueError(f"{clave} debe ser yes o no.")
        partes.append(f"{atributo}={valor}")
    modo = datos.get("authentication", "windows").lower()
    if modo == "windows":
        partes.append("Trusted_Connection=yes")
    elif modo == "sql":
        if not datos.get("username") or not datos.get("password"):
            raise ValueError("Complete username y password en config.ini.")
        partes.extend(["UID=" + escapar(datos["username"]),
                       "PWD=" + escapar(datos["password"])])
    else:
        raise ValueError("authentication debe ser windows o sql.")
    return pyodbc.connect(";".join(partes), autocommit=False, timeout=10)


@contextmanager
def transaccion():
    conexion = conectar()
    try:
        conexion.timeout = 30
        cursor = conexion.cursor()
        cursor.execute("SET NOCOUNT ON; SET XACT_ABORT ON;")
        yield cursor
        conexion.commit()
    except BaseException:
        try:
            conexion.rollback()
        except pyodbc.Error:
            pass  # Conservar el error original si la conexión ya se perdió.
        raise
    finally:
        conexion.close()
