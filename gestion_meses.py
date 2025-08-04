import json
import calendar
from datetime import date
from pathlib import Path

# Rutas de los archivos
INVENTARIO_PATH = Path("data/inventario.json")
VENTAS_PATH = Path("data/ventas.json")
CAPITAL_PATH = Path("data/capital.json")

def cargar_json(path):
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def guardar_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def completar_fechas_mes(path, año, mes):
    """
    Agrega todas las fechas del mes en el JSON si no existen.
    Si el archivo es inventario.json -> asigna lista vacía []
    Si es ventas o capital -> asigna {} como valor base.
    """
    data = cargar_json(path)
    dias_mes = calendar.monthrange(año, mes)[1]

    for d in range(1, dias_mes + 1):
        fecha_str = date(año, mes, d).isoformat()
        if fecha_str not in data:
            # Inventario: lista vacía
            if path == INVENTARIO_PATH:
                data[fecha_str] = []
            else:
                data[fecha_str] = {}

    guardar_json(path, data)

def generar_mes_siguiente(path, año, mes):
    """
    Crea todas las fechas del mes siguiente en el JSON.
    """
    siguiente_mes = mes + 1 if mes < 12 else 1
    siguiente_año = año if mes < 12 else año + 1
    dias_siguiente_mes = calendar.monthrange(siguiente_año, siguiente_mes)[1]

    data = cargar_json(path)

    for d in range(1, dias_siguiente_mes + 1):
        fecha_str = date(siguiente_año, siguiente_mes, d).isoformat()
        if fecha_str not in data:
            if path == INVENTARIO_PATH:
                data[fecha_str] = []
            else:
                data[fecha_str] = {}

    guardar_json(path, data)

def gestionar_fechas():
    """
    Se ejecuta cada vez que abras el sistema.
    - Completa días faltantes del mes actual.
    - Si es el último día del mes, genera el mes siguiente.
    """
    hoy = date.today()
    año, mes, dia = hoy.year, hoy.month, hoy.day
    ultimo_dia = calendar.monthrange(año, mes)[1]

    # Archivos a gestionar
    archivos = [INVENTARIO_PATH, VENTAS_PATH, CAPITAL_PATH]

    # Completar fechas del mes actual
    for archivo in archivos:
        completar_fechas_mes(archivo, año, mes)

    # Si es el último día, crear el mes siguiente
    if dia == ultimo_dia:
        for archivo in archivos:
            generar_mes_siguiente(archivo, año, mes)
