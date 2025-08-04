import json
from pathlib import Path
from datetime import date
from productos import cargar_productos

import inventario
import ventas
import pedidos

CAPITAL_PATH = Path("data/capital.json")


def cargar_capital():
    if CAPITAL_PATH.exists():
        with open(CAPITAL_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def guardar_capital(data):
    with open(CAPITAL_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def generar_resumen():
    # Cargar datos existentes
    capital_data = cargar_capital()
    productos = cargar_productos()

    # Crear diccionario para lookup rápido
    productos_dict = {p["nombre"].lower(): p for p in productos}

    # Obtener todas las fechas únicas
    fechas = set()
    fechas.update(inventario.cargar_inventario().keys())
    fechas.update(ventas.cargar_ventas().keys())
    fechas.update(pedidos.cargar_pedidos().keys())
    fechas = sorted(fechas)

    efectivo_anterior = None

    for f in fechas:
        fecha_obj = date.fromisoformat(f)
        pedido_total = pedidos.calcular_total_pedidos(fecha_obj)
        inventario_total = sum(p["costo_total"] for p in inventario.calcular_total_por_fecha(f))
        ventas_dia = ventas.obtener_ventas_por_fecha(fecha_obj)
        ventas_total = sum(v["valor_total"] for v in ventas_dia)

        # ✅ Tomar ganancia directamente desde ventas.json
        ganancia_total = sum(v.get("ganancia", 0) for v in ventas_dia)

        # Si la fecha no está, la creamos con valores base
        if f not in capital_data:
            capital_data[f] = {
                "pedido": pedido_total,
                "inventario": inventario_total,
                "ventas": ventas_total,
                "efectivo": 0,
                "capital": 0,
                "ganancia": ganancia_total
            }

        # Actualizamos datos por si hubo cambios
        capital_data[f]["pedido"] = pedido_total
        capital_data[f]["inventario"] = inventario_total
        capital_data[f]["ventas"] = ventas_total
        capital_data[f]["ganancia"] = ganancia_total

        # Efectivo
        if efectivo_anterior is not None:
            capital_data[f]["efectivo"] = efectivo_anterior - pedido_total + ventas_total

        # Capital
        capital_data[f]["capital"] = inventario_total + capital_data[f]["efectivo"]

        efectivo_anterior = capital_data[f]["efectivo"]

    guardar_capital(capital_data)
    return capital_data
