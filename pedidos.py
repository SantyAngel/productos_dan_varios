import json
from pathlib import Path
from datetime import date
from productos import obtener_producto



def validar_producto_en_inventario(nombre):
    from inventario import cargar_inventario  # ✅ Importación diferida
    inventario = cargar_inventario()
    return any(p["nombre"] == nombre for p in inventario)


PEDIDOS_PATH = Path("data/pedidos.json")

# ======================================================
# FUNCIONES BÁSICAS
# ======================================================
def cargar_pedidos():
    """Carga los pedidos desde el archivo JSON."""
    if PEDIDOS_PATH.exists():
        with open(PEDIDOS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def guardar_pedidos(data):
    """Guarda los pedidos en el archivo JSON."""
    with open(PEDIDOS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# ======================================================
# AGREGAR PEDIDO (CON VALIDACIÓN DE INVENTARIO)
# ======================================================
def agregar_pedido(nombre, cantidad, precio_unitario=None, fecha=None):
    """
    Registra un pedido en el archivo JSON.
    Antes de agregar, valida que el producto exista en el inventario para la fecha.
    Si el producto no está en el inventario, lanza un error (no modifica pedidos.json).
    
    :param nombre: str -> Nombre del producto
    :param cantidad: int -> Cantidad pedida
    :param precio_unitario: float -> Precio unitario (opcional)
    :param fecha: datetime.date -> Fecha del pedido (por defecto hoy)
    """
    if fecha is None:
        fecha = date.today()
    fecha_str = fecha.isoformat()

    # ✅ Verificar si el producto existe en inventario para esa fecha
    from inventario import cargar_inventario  # ✅ Import diferido para evitar ciclo
    inventario = cargar_inventario()
    if fecha_str not in inventario or all(p["nombre"] != nombre for p in inventario[fecha_str]):
        raise ValueError(f"No existe el producto '{nombre}' en el inventario para la fecha {fecha_str}. "
                         "No se puede registrar el pedido.")

    # ✅ Si no se proporciona precio, obtenerlo desde productos.json
    if precio_unitario is None:
        producto = obtener_producto(nombre)
        if producto:
            precio_unitario = producto["costo_unitario"]
        else:
            raise ValueError(f"No se encontró el producto '{nombre}' en productos.json.")

    pedidos = cargar_pedidos()
    if fecha_str not in pedidos:
        pedidos[fecha_str] = []

    # ✅ Si el producto ya existe en la fecha, sumamos la cantidad
    for pedido in pedidos[fecha_str]:
        if pedido["nombre"] == nombre:
            pedido["cantidad"] += cantidad
            pedido["valor_total"] = round(pedido["cantidad"] * pedido["precio_unitario"], 2)
            guardar_pedidos(pedidos)
            return

    # ✅ Si no existe, lo añadimos
    pedidos[fecha_str].append({
        "nombre": nombre,
        "cantidad": cantidad,
        "precio_unitario": precio_unitario,
        "valor_total": round(cantidad * precio_unitario, 2)
    })

    guardar_pedidos(pedidos)


# ======================================================
# OBTENER Y CALCULAR
# ======================================================
def obtener_pedidos_por_fecha(fecha):
    """Devuelve la lista de pedidos de una fecha específica."""
    return cargar_pedidos().get(fecha.isoformat(), [])


def calcular_total_pedidos(fecha):
    """Calcula el total de pedidos para una fecha específica."""
    return sum(p["valor_total"] for p in obtener_pedidos_por_fecha(fecha))


def obtener_pedido(fecha, nombre_producto):
    """Obtiene un pedido específico según la fecha y el nombre del producto."""
    lista = obtener_pedidos_por_fecha(fecha)
    for pedido in lista:
        if pedido["nombre"] == nombre_producto:
            return pedido
    return None


# ======================================================
# EDITAR Y ELIMINAR
# ======================================================
def editar_pedido(fecha, nombre_producto, nueva_cantidad=None, nuevo_precio=None):
    """
    Edita los datos de un pedido (cantidad, precio) y recalcula el valor total.
    """
    fecha_str = fecha.isoformat()
    pedidos = cargar_pedidos()

    if fecha_str not in pedidos:
        raise ValueError(f"No hay pedidos registrados en la fecha {fecha_str}.")

    for pedido in pedidos[fecha_str]:
        if pedido["nombre"] == nombre_producto:
            if nueva_cantidad is not None:
                pedido["cantidad"] = nueva_cantidad

            if nuevo_precio is not None:
                pedido["precio_unitario"] = nuevo_precio

            # ✅ Recalcular total
            pedido["valor_total"] = round(pedido["cantidad"] * pedido["precio_unitario"], 2)
            guardar_pedidos(pedidos)
            return True

    raise ValueError(f"No se encontró el pedido para '{nombre_producto}' en la fecha {fecha_str}.")


def eliminar_pedido(fecha, nombre_producto):
    """Elimina un pedido específico."""
    fecha_str = fecha.isoformat()
    pedidos = cargar_pedidos()

    if fecha_str not in pedidos:
        raise ValueError(f"No hay pedidos registrados en la fecha {fecha_str}.")

    pedidos[fecha_str] = [p for p in pedidos[fecha_str] if p["nombre"] != nombre_producto]

    # ✅ Si la fecha queda vacía, eliminar la clave
    if not pedidos[fecha_str]:
        pedidos.pop(fecha_str)

    guardar_pedidos(pedidos)
    return True
