from pathlib import Path
from datetime import datetime, date
import json
from inventario import cargar_inventario, guardar_inventario
from ventas import cargar_ventas, guardar_ventas
from pedidos import cargar_pedidos, guardar_pedidos

PRODUCTOS_PATH = Path("data/productos.json")

def cargar_productos():
    """Carga la lista de productos desde productos.json."""
    if PRODUCTOS_PATH.exists():
        with open(PRODUCTOS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def agregar_producto(nombre, costo_unitario, precio_venta=None, fecha_creacion=None):
    """
    Agrega un nuevo producto a productos.json con precio de venta y fecha de creación.
    :param nombre: str -> Nombre del producto
    :param costo_unitario: float -> Precio de costo
    :param precio_venta: float -> Precio de venta (opcional)
    :param fecha_creacion: str (YYYY-MM-DD) -> Fecha de creación (opcional)
    """
    productos = cargar_productos()

    # ✅ Verificar si ya existe
    for p in productos:
        if p["nombre"].lower() == nombre.lower():
            raise ValueError(f"El producto '{nombre}' ya existe.")

    # ✅ Validar costo_unitario (convertir y limpiar)
    try:
        costo_unitario = float(str(costo_unitario).replace(",", "").replace(" ", ""))
    except ValueError:
        raise ValueError("El costo unitario debe ser un número válido.")

    # ✅ Validar precio_venta (opcional)
    if precio_venta is not None and str(precio_venta).strip() != "":
        try:
            precio_venta = float(str(precio_venta).replace(",", "").replace(" ", ""))
        except ValueError:
            raise ValueError("El precio de venta debe ser un número válido (sin símbolos).")
    else:
        precio_venta = costo_unitario  # Si no se indica, igual al costo

    # ✅ Determinar la fecha
    if fecha_creacion:
        try:
            # Validamos formato
            datetime.strptime(fecha_creacion, "%Y-%m-%d")
        except ValueError:
            raise ValueError("La fecha debe estar en formato YYYY-MM-DD.")
    else:
        fecha_creacion = date.today().isoformat()

    # ✅ Añadir nuevo producto
    nuevo_producto = {
        "nombre": nombre,
        "costo_unitario": costo_unitario,
        "precio_venta": precio_venta,
        "fecha_creacion": fecha_creacion
    }
    productos.append(nuevo_producto)

    # ✅ Guardar archivo actualizado
    with open(PRODUCTOS_PATH, "w", encoding="utf-8") as f:
        json.dump(productos, f, indent=4)

    return f"Producto '{nombre}' agregado correctamente con costo {costo_unitario} y precio de venta {precio_venta}."


def eliminar_producto(nombre, fecha_inicio):
    """
    Elimina un producto desde una fecha específica en productos.json, inventario.json, ventas.json, y pedidos.json.
    :param nombre: str -> Nombre del producto
    :param fecha_inicio: str -> Fecha (YYYY-MM-DD) desde la que eliminar
    """
    try:
        fecha_inicio_obj = datetime.strptime(fecha_inicio, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("La fecha debe estar en formato YYYY-MM-DD.")

    # ✅ 1. Eliminar del inventario.json desde fecha_inicio
    inventario = cargar_inventario()
    for f in list(inventario.keys()):
        if date.fromisoformat(f) >= fecha_inicio_obj:
            inventario[f] = [p for p in inventario[f] if p["nombre"].lower() != nombre.lower()]
    guardar_inventario(inventario)

    # ✅ 2. Eliminar de ventas.json desde fecha_inicio
    ventas = cargar_ventas()
    for f in list(ventas.keys()):
        if date.fromisoformat(f) >= fecha_inicio_obj:
            ventas[f] = [v for v in ventas[f] if v["nombre"].lower() != nombre.lower()]
    guardar_ventas(ventas)

    # ✅ 3. Eliminar de pedidos.json desde fecha_inicio
    pedidos = cargar_pedidos()
    for f in list(pedidos.keys()):
        if date.fromisoformat(f) >= fecha_inicio_obj:
            pedidos[f] = [p for p in pedidos[f] if p["nombre"].lower() != nombre.lower()]
    guardar_pedidos(pedidos)

    # ✅ 4. Opcional: Eliminar del productos.json completamente
    if PRODUCTOS_PATH.exists():
        with open(PRODUCTOS_PATH, "r", encoding="utf-8") as f:
            productos = json.load(f)
        productos = [p for p in productos if p["nombre"].lower() != nombre.lower()]
        with open(PRODUCTOS_PATH, "w", encoding="utf-8") as f:
            json.dump(productos, f, indent=4)

    return f"Producto '{nombre}' eliminado desde {fecha_inicio} en inventario, ventas y pedidos."
