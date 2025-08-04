import json
from pathlib import Path
from datetime import date, datetime
from productos import cargar_productos, obtener_producto
from stock import obtener_stock_actual


VENTAS_PATH = Path("data/ventas.json")


def cargar_ventas():
    if VENTAS_PATH.exists():
        with open(VENTAS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def guardar_ventas(data):
    with open(VENTAS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def agregar_venta(nombre, cantidad, precio_unitario=None, precio_venta=None, fecha=None):
    if fecha is None:
        fecha = date.today()
    fecha_str = fecha.isoformat()

    stock_disponible = obtener_stock_actual(nombre, fecha)
    if stock_disponible is None:
        raise ValueError(f"No hay inventario registrado para '{nombre}' en la fecha {fecha_str}.")
    if cantidad > stock_disponible:
        raise ValueError(
            f"La cantidad que ingresaste ({cantidad}) es superior al stock disponible "
            f"({stock_disponible}) para '{nombre}' en la fecha {fecha_str}."
        )

    if precio_unitario is None:
        producto = obtener_producto(nombre)
        if producto:
            precio_unitario = producto["costo_unitario"]
        else:
            raise ValueError(f"No se encontró el producto '{nombre}'.")

    if precio_venta is None:
        precio_venta = precio_unitario

    ventas = cargar_ventas()

    if fecha_str not in ventas:
        ventas[fecha_str] = []

    # Buscar si ya existe una venta con el mismo producto, precio_unitario y precio_venta
    for venta in ventas[fecha_str]:
        if (
            venta["nombre"] == nombre and
            venta["precio_unitario"] == precio_unitario and
            venta["precio_venta"] == precio_venta
        ):
            venta["cantidad"] += cantidad
            venta["valor_total"] = venta["cantidad"] * venta["precio_unitario"]
            venta["valor_total_venta"] = venta["cantidad"] * venta["precio_venta"]
            venta["ganancia"] = round(venta["valor_total_venta"] - venta["valor_total"], 2)
            guardar_ventas(ventas)
            return

    # Si no se encontró una venta exactamente igual, añadir una nueva
    ventas[fecha_str].append({
        "nombre": nombre,
        "cantidad": cantidad,
        "precio_unitario": precio_unitario,
        "precio_venta": precio_venta,
        "valor_total": cantidad * precio_unitario,
        "valor_total_venta": cantidad * precio_venta,
        "ganancia": round((cantidad * precio_venta) - (cantidad * precio_unitario), 2)
    })

    guardar_ventas(ventas)


def obtener_ventas_por_fecha(fecha):
    fecha_str = fecha.isoformat()
    ventas = cargar_ventas()
    return ventas.get(fecha_str, [])


def calcular_total_ventas(fecha):
    lista = obtener_ventas_por_fecha(fecha)
    return sum(v.get("valor_total_venta", v["valor_total"]) for v in lista)


def obtener_venta(fecha, nombre_producto):
    fecha_str = fecha.isoformat()
    ventas = cargar_ventas()
    if fecha_str in ventas:
        for venta in ventas[fecha_str]:
            if venta["nombre"] == nombre_producto:
                return venta
    return None


def editar_venta(fecha, nombre_producto, nueva_cantidad=None, nuevo_precio=None, nuevo_precio_venta=None):
    fecha_str = fecha.isoformat()
    ventas = cargar_ventas()

    if fecha_str not in ventas:
        raise ValueError(f"No hay ventas registradas en la fecha {fecha_str}.")

    for venta in ventas[fecha_str]:
        if venta["nombre"] == nombre_producto:
            if nueva_cantidad is not None:
                stock_disponible = obtener_stock_actual(nombre_producto, fecha)
                if stock_disponible is None:
                    raise ValueError(f"No hay inventario registrado para '{nombre_producto}' en la fecha {fecha_str}.")

                diferencia = nueva_cantidad - venta["cantidad"]
                if diferencia > stock_disponible:
                    raise ValueError(
                        f"La cantidad seleccionada ({nueva_cantidad}) es superior al stock disponible "
                        f"({stock_disponible}) para '{nombre_producto}' en la fecha {fecha_str}."
                    )
                venta["cantidad"] = nueva_cantidad

            if nuevo_precio is not None:
                venta["precio_unitario"] = nuevo_precio

            if nuevo_precio_venta is not None:
                venta["precio_venta"] = nuevo_precio_venta

            if "precio_venta" not in venta:
                venta["precio_venta"] = venta["precio_unitario"]

            venta["valor_total"] = venta["cantidad"] * venta["precio_unitario"]
            venta["valor_total_venta"] = venta["cantidad"] * venta["precio_venta"]
            venta["ganancia"] = round(venta["valor_total_venta"] - venta["valor_total"], 2)

            guardar_ventas(ventas)
            return True

    raise ValueError(f"No se encontró la venta para '{nombre_producto}' en la fecha {fecha_str}.")


def eliminar_venta(fecha, nombre_producto):
    fecha_str = fecha.isoformat()
    ventas = cargar_ventas()

    if fecha_str not in ventas:
        raise ValueError(f"No hay ventas registradas en la fecha {fecha_str}.")

    for i, venta in enumerate(ventas[fecha_str]):
        if venta["nombre"] == nombre_producto:
            ventas[fecha_str].pop(i)
            if not ventas[fecha_str]:
                del ventas[fecha_str]
            guardar_ventas(ventas)
            return True

    raise ValueError(f"No se encontró la venta para '{nombre_producto}' en la fecha {fecha_str}.")


# ✅ Utilidades para filtros de "modo todos" y "modo mes"

def obtener_ventas_todas():
    """Devuelve todas las ventas agrupadas por fecha."""
    ventas = cargar_ventas()
    resultado = []
    for fecha_str in sorted(ventas.keys()):
        dia = {
            "fecha": fecha_str,
            "ventas": ventas[fecha_str],
            "total": sum(v.get("valor_total_venta", v["valor_total"]) for v in ventas[fecha_str])
        }
        resultado.append(dia)
    return resultado


def obtener_ventas_por_mes(mes_str):
    """Devuelve todas las ventas del mes YYYY-MM."""
    ventas = cargar_ventas()
    resultado = []
    for fecha_str, lista in ventas.items():
        if fecha_str.startswith(mes_str):
            dia = {
                "fecha": fecha_str,
                "ventas": lista,
                "total": sum(v.get("valor_total_venta", v["valor_total"]) for v in lista)
            }
            resultado.append(dia)
    resultado.sort(key=lambda d: d["fecha"])
    return resultado
