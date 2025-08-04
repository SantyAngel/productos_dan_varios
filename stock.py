# stock.py

from pathlib import Path
import json
from datetime import date

DATA_PATH = Path("data/inventario.json")

def obtener_stock_actual(nombre, fecha):
    fecha_str = fecha.isoformat()
    if not DATA_PATH.exists():
        return None
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        inventario = json.load(f)
    productos = inventario.get(fecha_str, [])
    for prod in productos:
        if prod["nombre"] == nombre:
            return prod["stock_inicial"] + prod["pedidos"] - prod["ventas"]
    return None
