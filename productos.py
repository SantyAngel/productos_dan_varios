import json
from pathlib import Path

PRODUCTOS_PATH = Path("data/productos.json")

def cargar_productos():
    if PRODUCTOS_PATH.exists():
        with open(PRODUCTOS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def obtener_producto(nombre):
    productos = cargar_productos()
    for p in productos:
        if p["nombre"] == nombre:
            return p
    return None
