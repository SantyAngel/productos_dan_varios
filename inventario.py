import json
from pathlib import Path
from datetime import date
from productos import cargar_productos
from ventas import obtener_ventas_por_fecha
from pedidos import obtener_pedidos_por_fecha  # ✅ Importar pedidos

DATA_PATH = Path("data/inventario.json")


def cargar_inventario():
    if DATA_PATH.exists():
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def guardar_inventario(inventario):
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(inventario, f, indent=4, ensure_ascii=False)


def generar_inventario_para_fecha(fecha, inventario, productos_ref, stock_anterior):
    """Genera inventario del día usando stock_anterior como base"""
    fecha_str = fecha.isoformat()
    ventas_dia = obtener_ventas_por_fecha(fecha)
    pedidos_dia = obtener_pedidos_por_fecha(fecha)  # ✅ Cargar pedidos reales

    inventario[fecha_str] = []  # Sobrescribir el día actual

    for ref in productos_ref:
        nombre = ref["nombre"]
        costo_unitario = ref["costo_unitario"]

        # ✅ Filtrar por fecha de creación
        fecha_creacion = ref.get("fecha_creacion")
        if fecha_creacion and fecha_creacion > fecha_str:
            continue

        stock_inicial = stock_anterior.get(nombre, 0)
        ventas = sum(v["cantidad"] for v in ventas_dia if v["nombre"] == nombre)
        pedidos = sum(p["cantidad"] for p in pedidos_dia if p["nombre"] == nombre)  # ✅ Real

        inventario[fecha_str].append({
            "nombre": nombre,
            "stock_inicial": stock_inicial,
            "pedidos": pedidos,
            "ventas": ventas,
            "costo_unitario": costo_unitario
        })


def actualizar_inventario_completo():
    """Actualiza todos los días del inventario en cascada"""
    inventario = cargar_inventario()
    productos_ref = cargar_productos()

    fechas = sorted(inventario.keys())
    if not fechas:
        return

    stock_anterior = {}

    for i, fecha_str in enumerate(fechas):
        fecha = date.fromisoformat(fecha_str)

        if i == 0:
            # Día inicial: respetar stock inicial del archivo
            productos_dia = inventario[fecha_str]
            stock_anterior = {
                p["nombre"]: p["stock_inicial"] + p.get("pedidos", 0) - p.get("ventas", 0)
                for p in productos_dia
            }
        else:
            # Día siguiente: recalcular en base al stock anterior
            generar_inventario_para_fecha(fecha, inventario, productos_ref, stock_anterior)
            stock_anterior = {
                p["nombre"]: p["stock_inicial"] + p.get("pedidos", 0) - p.get("ventas", 0)
                for p in inventario[fecha_str]
            }

    guardar_inventario(inventario)


def obtener_datos_fecha(fecha_str):
    inventario = cargar_inventario()
    return inventario.get(fecha_str, [])


def calcular_total_por_fecha(fecha_str):
    inventario = cargar_inventario()
    productos = inventario.get(fecha_str, [])

    resultados = []
    for prod in productos:
        stock_inicial = prod.get("stock_inicial", 0)
        pedidos = prod.get("pedidos", 0)
        ventas = prod.get("ventas", 0)
        costo_unitario = prod.get("costo_unitario", 0)

        stock_actual = stock_inicial + pedidos - ventas
        costo_total = round(stock_actual * costo_unitario, 2)

        resultados.append({
            **prod,
            "stock_actual": stock_actual,
            "costo_total": costo_total
        })

    return resultados
