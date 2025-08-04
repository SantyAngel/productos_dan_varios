from fastapi import FastAPI, Request, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from datetime import date, datetime

import inventario
import ventas
import pedidos
from productos import cargar_productos
from anadir_producto import agregar_producto, eliminar_producto
import capital
from gestion_meses import gestionar_fechas

app = FastAPI()
templates = Jinja2Templates(directory="templates")


gestionar_fechas()


# ✅ Filtro personalizado para formato de dinero
def formato_moneda(valor):
    if not isinstance(valor, (int, float)):
        return valor
    valor_str = f"{valor:,.2f}"
    valor_str = valor_str.replace(",", "X").replace(".", ",").replace("X", ".")
    partes = valor_str.split(",")[0].split(".")
    if len(partes) > 2:
        partes[0] = partes[0] + "'"
        valor_str = "'".join([partes[0], ".".join(partes[1:])]) + "," + valor_str.split(",")[1]
    return valor_str

templates.env.filters["moneda"] = formato_moneda


@app.get("/", response_class=HTMLResponse)
def home():
    return RedirectResponse(url="/inventario", status_code=302)


''' INVENTARIO ----------------------------------- '''
@app.get("/inventario", response_class=HTMLResponse)
def ver_inventario(request: Request, fecha: str = Query(None), modo: str = Query(None), mes: str = Query(None)):
    inventario.actualizar_inventario_completo()
    data = inventario.cargar_inventario()

    # ✅ Filtro por mes
    if mes:
        productos_por_mes = []
        for f in sorted(data.keys()):
            if f.startswith(mes):
                productos = inventario.calcular_total_por_fecha(f)
                productos_por_mes.append({
                    "fecha": f,
                    "productos": productos
                })
        return templates.TemplateResponse("inventario.html", {
            "request": request,
            "modo": "mes",
            "mes": mes,
            "todos": productos_por_mes
        })

    # ✅ Filtro por fecha
    if fecha:
        if fecha.lower() == "hoy":
            fecha_obj = date.today()
        else:
            fecha_obj = date.fromisoformat(fecha)
        productos = inventario.calcular_total_por_fecha(fecha_obj.isoformat())
        return templates.TemplateResponse("inventario.html", {
            "request": request,
            "modo": "fecha",
            "fecha": fecha_obj.isoformat(),
            "productos": productos
        })

    # ✅ Mostrar todo
    todo = []
    for f in sorted(data.keys()):
        productos = inventario.calcular_total_por_fecha(f)
        todo.append({
            "fecha": f,
            "productos": productos
        })
    return templates.TemplateResponse("inventario.html", {
        "request": request,
        "modo": "todos",
        "todos": todo
    })


''' VENTAS ----------------------------------- '''
@app.get("/ventas", response_class=HTMLResponse)
def vista_ventas(request: Request, fecha: str = None, modo: str = None, mes: str = None):
    data = ventas.cargar_ventas()

    # ✅ Filtro por mes
    if mes:
        ventas_por_mes = []
        for f in sorted(data.keys()):
            if f.startswith(mes):  # ejemplo: f = "2025-07-24", mes = "2025-07"
                lista = ventas.obtener_ventas_por_fecha(date.fromisoformat(f))
                total = sum(v["valor_total"] for v in lista)
                ventas_por_mes.append({"fecha": f, "ventas": lista, "total": total})

        return templates.TemplateResponse("ventas.html", {
            "request": request,
            "modo": "mes",
            "mes": mes,
            "todos": ventas_por_mes,
            "productos": cargar_productos()
        })

    # ✅ Modo "todos"
    if modo == "todos":
        todos = []
        for f in sorted(data.keys()):
            lista = ventas.obtener_ventas_por_fecha(date.fromisoformat(f))
            total = sum(v["valor_total"] for v in lista)
            todos.append({"fecha": f, "ventas": lista, "total": total})
        return templates.TemplateResponse("ventas.html", {
            "request": request,
            "modo": "todos",
            "todos": todos,
            "productos": cargar_productos()
        })

    # ✅ Si no hay fecha, mostramos hoy
    if not fecha or fecha.lower() == "hoy":
        fecha = date.today().isoformat()

    fecha_obj = date.fromisoformat(fecha)
    ventas_dia = sorted(ventas.obtener_ventas_por_fecha(fecha_obj), key=lambda v: v.get("hora", ""))
    total = sum(v["valor_total"] for v in ventas_dia)

    return templates.TemplateResponse("ventas.html", {
        "request": request,
        "modo": "fecha",
        "fecha": fecha,
        "ventas": ventas_dia,
        "total": total,
        "productos": cargar_productos()
    })



@app.post("/ventas/agregar", response_class=HTMLResponse)
async def registrar_venta(
    request: Request,
    nombre: str = Form(...),
    cantidad: int = Form(...),
    precio_unitario: float = Form(...),
    precio_venta: float = Form(...),
    fecha: str = Form(...)
):
    fecha_obj = datetime.strptime(fecha, "%Y-%m-%d").date()
    try:
        ventas.agregar_venta(nombre, cantidad, precio_unitario, precio_venta, fecha_obj)
        inventario.actualizar_inventario_completo()
        return RedirectResponse(url=f"/ventas?fecha={fecha}", status_code=303)
    except ValueError as e:
        ventas_dia = ventas.obtener_ventas_por_fecha(fecha_obj)
        total = ventas.calcular_total_ventas(fecha_obj)
        return templates.TemplateResponse("ventas.html", {
            "request": request,
            "modo": "fecha",
            "fecha": fecha,
            "ventas": ventas_dia,
            "total": total,
            "productos": cargar_productos(),
            "mensaje": str(e)
        })


@app.get("/ventas/editar")
def mostrar_editar_venta(fecha: str, nombre: str, request: Request):
    fecha_obj = date.fromisoformat(fecha)
    venta = ventas.obtener_venta(fecha_obj, nombre)
    if not venta:
        return {"error": "Venta no encontrada"}
    return templates.TemplateResponse("editar_venta.html", {
        "request": request,
        "venta": venta,
        "fecha": fecha
    })


@app.post("/ventas/editar")
def editar_venta_post(
    request: Request,
    fecha: str = Form(...),
    nombre: str = Form(...),
    cantidad: int = Form(...),
    precio: float = Form(...)
):
    fecha_obj = date.fromisoformat(fecha)
    try:
        ventas.editar_venta(fecha_obj, nombre, nueva_cantidad=cantidad, nuevo_precio=precio)
        return RedirectResponse(url=f"/ventas?fecha={fecha}", status_code=303)
    except ValueError as e:
        venta = ventas.obtener_venta(fecha_obj, nombre)
        return templates.TemplateResponse("editar_venta.html", {
            "request": request,
            "venta": venta,
            "fecha": fecha,
            "mensaje": str(e)
        })


@app.post("/ventas/eliminar")
def eliminar_venta_post(fecha: str = Form(...), nombre: str = Form(...)):
    fecha_obj = date.fromisoformat(fecha)
    ventas.eliminar_venta(fecha_obj, nombre)
    return RedirectResponse(url=f"/ventas?fecha={fecha}", status_code=303)


''' PEDIDOS ----------------------------------- '''
# --- PEDIDOS ---
@app.get("/pedidos", response_class=HTMLResponse)
def vista_pedidos(request: Request, fecha: str = None, modo: str = None):
    data = pedidos.cargar_pedidos()

    if modo == "todos":
        todos = []
        for f in sorted(data.keys()):
            lista = pedidos.obtener_pedidos_por_fecha(date.fromisoformat(f))
            total = sum(p["valor_total"] for p in lista)
            todos.append({"fecha": f, "pedidos": lista, "total": total})
        return templates.TemplateResponse("pedidos.html", {
            "request": request,
            "modo": "todos",
            "todos": todos,
            "productos": cargar_productos()
        })

    if not fecha or fecha.lower() == "hoy":
        fecha = date.today().isoformat()

    fecha_obj = date.fromisoformat(fecha)
    pedidos_dia = pedidos.obtener_pedidos_por_fecha(fecha_obj)
    total = pedidos.calcular_total_pedidos(fecha_obj)

    return templates.TemplateResponse("pedidos.html", {
        "request": request,
        "modo": "fecha",
        "fecha": fecha,
        "pedidos": pedidos_dia,
        "total": total,
        "productos": cargar_productos()
    })


@app.post("/pedidos/agregar")
async def registrar_pedido(request: Request, nombre: str = Form(...), cantidad: int = Form(...),
                            precio_unitario: float = Form(None), fecha: str = Form(...)):
    fecha_obj = date.fromisoformat(fecha)
    try:
        pedidos.agregar_pedido(nombre, cantidad, precio_unitario, fecha_obj)
        inventario.actualizar_inventario_completo()
        return RedirectResponse(url=f"/pedidos?fecha={fecha}", status_code=303)
    except ValueError as e:
        # ✅ Renderizamos la misma vista con el error
        pedidos_dia = pedidos.obtener_pedidos_por_fecha(fecha_obj)
        total = pedidos.calcular_total_pedidos(fecha_obj)
        return templates.TemplateResponse("pedidos.html", {
            "request": request,
            "modo": "fecha",
            "fecha": fecha,
            "pedidos": pedidos_dia,
            "total": total,
            "productos": cargar_productos(),
            "error": str(e)  # ✅ Pasamos el mensaje de error
        })


@app.get("/pedidos/editar")
def mostrar_editar_pedido(request: Request, fecha: str, nombre: str):
    fecha_obj = date.fromisoformat(fecha)
    pedido = pedidos.obtener_pedido(fecha_obj, nombre)
    if not pedido:
        return RedirectResponse(url=f"/pedidos?fecha={fecha}", status_code=303)
    return templates.TemplateResponse("editar_pedido.html", {
        "request": request,
        "pedido": pedido,
        "fecha": fecha
    })


@app.post("/pedidos/editar")
def editar_pedido_post(
    request: Request,
    fecha: str = Form(...),
    nombre: str = Form(...),
    cantidad: int = Form(...),
    precio: float = Form(...)
):
    fecha_obj = date.fromisoformat(fecha)
    try:
        pedidos.editar_pedido(fecha_obj, nombre, nueva_cantidad=cantidad, nuevo_precio=precio)
        inventario.actualizar_inventario_completo()
        return RedirectResponse(url=f"/pedidos?fecha={fecha}", status_code=303)
    except ValueError as e:
        pedido = pedidos.obtener_pedido(fecha_obj, nombre)
        return templates.TemplateResponse("editar_pedido.html", {
            "request": request,
            "pedido": pedido,
            "fecha": fecha,
            "mensaje": str(e)
        })


@app.post("/pedidos/eliminar")
def eliminar_pedido_post(fecha: str = Form(...), nombre: str = Form(...)):
    fecha_obj = date.fromisoformat(fecha)
    pedidos.eliminar_pedido(fecha_obj, nombre)
    inventario.actualizar_inventario_completo()
    return RedirectResponse(url=f"/pedidos?fecha={fecha}", status_code=303)


''' AÑADIR / ELIMINAR PRODUCTO ----------------------------------- '''
@app.get("/anadir-producto", response_class=HTMLResponse)
def mostrar_formulario_producto(request: Request):
    return templates.TemplateResponse("anadir_producto.html", {"request": request})


@app.post("/anadir-producto", response_class=HTMLResponse)
def guardar_producto(
    request: Request,
    nombre: str = Form(...),
    costo_unitario: str = Form(...),
    precio_venta: str = Form(""),  # viene como string
    fecha_creacion: str = Form("")
):
    try:
        # Convertir costo_unitario
        try:
            costo_unitario = float(costo_unitario)
        except ValueError:
            return templates.TemplateResponse("anadir_producto.html", {
                "request": request,
                "error": "El costo unitario debe ser un número válido."
            })

        # Si precio_venta viene vacío, poner None
        precio_venta = float(precio_venta) if precio_venta.strip() else None

        # Si fecha_creacion viene vacío, poner None
        fecha_creacion = fecha_creacion.strip() or None

        # Llamada correcta
        mensaje = agregar_producto(nombre, costo_unitario, precio_venta, fecha_creacion)

        inventario.actualizar_inventario_completo()
        return templates.TemplateResponse("anadir_producto.html", {
            "request": request,
            "mensaje": mensaje
        })
    except ValueError as e:
        return templates.TemplateResponse("anadir_producto.html", {
            "request": request,
            "error": str(e)
        })


@app.post("/eliminar-producto", response_class=HTMLResponse)
async def eliminar_producto_post(
    request: Request,
    nombre: str = Form(...),
    fecha_inicio: str = Form(...)
):
    try:
        mensaje = eliminar_producto(nombre, fecha_inicio)
        inventario.actualizar_inventario_completo()
        return templates.TemplateResponse("anadir_producto.html", {
            "request": request,
            "mensaje": mensaje
        })
    except ValueError as e:
        return templates.TemplateResponse("anadir_producto.html", {
            "request": request,
            "error": str(e)
        })


''' CAPITAL ----------------------------------- '''
@app.get("/capital", response_class=HTMLResponse)
def vista_capital(request: Request):
    resumen = capital.generar_resumen()
    return templates.TemplateResponse("capital.html", {
        "request": request,
        "resumen": resumen
    })
