import json
import os
import flet as ft

def crear_boton(texto: str, on_click=None, secundario: bool = False):
    """Crea un botón compatible evitando fallos si ElevatedButton/OutlinedButton cambian."""
    if secundario and hasattr(ft, "OutlinedButton"):
        return ft.OutlinedButton(texto, on_click=on_click)
    if not secundario and hasattr(ft, "ElevatedButton"):
        return ft.ElevatedButton(texto, on_click=on_click)
    return ft.Button(texto, on_click=on_click)


def crear_borde(color, ancho: float = 1.0):
    """Crea un borde compatible si Border.all no está expuesto en este build."""
    if hasattr(ft, "Border") and hasattr(ft.Border, "all"):
        return ft.Border.all(ancho, color)
    lado = ft.BorderSide(ancho, color)
    return ft.Border(left=lado, top=lado, right=lado, bottom=lado)


def main(page: ft.Page):
    page.title = "Registro de Ventas del Día (Flet 1.1.2)"
    page.scroll = ft.ScrollMode.AUTO
    page.padding = 16

    ventas: list[dict] = []  # {"num": int, "producto": str, "metodo": str, "pago": str}
    editando_idx: int | None = None

    txt_producto = ft.TextField(
        label="Producto",
        max_length=35,
        width=260,
    )
    txt_metodo = ft.TextField(
        label="Método de pago",
        max_length=25,
        width=210,
    )
    txt_pago = ft.TextField(
        label="Pago (ej. 10$ o 500 Bs)",
        max_length=20,
        width=180,
    )

    txt_titulo_form = ft.Text("Nueva venta", weight=ft.FontWeight.BOLD, size=12)

    contenedor_formulario = ft.Container(
        visible=False,
        padding=12,
        border=crear_borde(ft.Colors.OUTLINE),
        border_radius=8,
    )
    lista_filas = ft.Column(spacing=8)

    def parsear_monto_y_moneda(texto_pago: str) -> tuple[float, str]:
        """Separa un valor numérico y detecta si es USD ($) o BS."""
        limpio = texto_pago.strip().lower().replace(",", ".")
        es_usd = any(token in limpio for token in ("$", "usd", "dolar", "dólar", "dolares", "dólares", "dolar", "divisas"))
        moneda = "USD" if es_usd else "BS"

        num_str = ""
        punto_usado = False
        for ch in limpio:
            if ch.isdigit():
                num_str += ch
            elif ch == "." and not punto_usado:
                num_str += ch
                punto_usado = True

        try:
            valor = float(num_str) if num_str else 0.0
        except ValueError:
            valor = 0.0
        return valor, moneda



    def cerrar_dialogo(dlg: ft.AlertDialog | None = None):
        if dlg is not None:
            dlg.open = False
        if hasattr(page, "close") and dlg is not None:
            try:
                page.close(dlg)
                page.update()
                return
            except TypeError:
                pass
        if hasattr(page, "pop_dialog"):
            page.pop_dialog()
        page.update()

    def mostrar_alerta(titulo: str, contenido: str):
        dlg = ft.AlertDialog(
            title=ft.Text(titulo),
            content=ft.Text(contenido),
        )

        def cerrar(e):
            cerrar_dialogo(dlg)

        dlg.actions = [ft.TextButton("Cerrar", on_click=cerrar)]
        page.show_dialog(dlg)

    def limpiar_y_cerrar_formulario():
        nonlocal editando_idx
        editando_idx = None
        txt_producto.value = ""
        txt_metodo.value = ""
        txt_pago.value = ""
        contenedor_formulario.visible = False

    def abrir_formulario(idx: int | None = None):
        nonlocal editando_idx
        editando_idx = idx
        fila = ventas[idx] if idx is not None else None

        txt_titulo_form.value = f"Editando venta #{fila['num']}" if fila else "Nueva venta"
        txt_producto.value = fila["producto"] if fila else ""
        txt_metodo.value = fila["metodo"] if fila else ""
        txt_pago.value = fila["pago"] if fila else ""
        contenedor_formulario.visible = True
        page.update()

    def cancelar_formulario(e):
        limpiar_y_cerrar_formulario()
        page.update()


    def obtener_ruta_archivo() -> str:
        base_dir = (
            os.environ.get("FLET_APP_STORAGE_DATA")
            or os.environ.get("APP_STORAGE_DATA")
            or os.path.dirname(os.path.abspath(__file__))
        )
        os.makedirs(base_dir, exist_ok=True)
        return os.path.join(base_dir, "ventas_hoy.json")

    ruta_ventas = obtener_ruta_archivo()

    def guardar_ventas():
        temp_path = f"{ruta_ventas}.tmp"
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(ventas, f, ensure_ascii=False, indent=2)
            os.replace(temp_path, ruta_ventas)
        except OSError:
            pass

    def cargar_ventas():
        if not os.path.exists(ruta_ventas):
            return
        try:
            with open(ruta_ventas, "r", encoding="utf-8") as f:
                datos = json.load(f)
            if isinstance(datos, list):
                ventas.clear()
                ventas.extend(datos)
        except (OSError, json.JSONDecodeError):
            pass


    def finalizar_venta(e):
        nonlocal editando_idx
        prod = (txt_producto.value or "").strip()
        met = (txt_metodo.value or "").strip()
        pag = (txt_pago.value or "").strip()

        if not prod or not met or not pag:
            mostrar_alerta(
                "Campos incompletos",
                "Completa Producto, Método de pago y Pago.",
            )
            return

        if editando_idx is None:
            ventas.append(
                {
                    "num": len(ventas) + 1,
                    "producto": prod,
                    "metodo": met,
                    "pago": pag,
                }
            )
        else:
            ventas[editando_idx]["producto"] = prod
            ventas[editando_idx]["metodo"] = met
            ventas[editando_idx]["pago"] = pag

        limpiar_y_cerrar_formulario()
        renderizar_filas()
        page.update()

        guardar_ventas()

    def renderizar_filas():
        lista_filas.controls.clear()
        for i, v in enumerate(ventas):
            fila_ui = ft.Container(
                padding=10,
                border=crear_borde(ft.Colors.OUTLINE_VARIANT),
                border_radius=8,
                content=ft.Row(
                    wrap=True,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(f"#{v['num']}", weight=ft.FontWeight.BOLD, width=45),
                        ft.Container(
                            content=ft.Text(
                                v["producto"],
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            width=180,
                        ),
                        ft.Container(
                            content=ft.Text(
                                v["metodo"],
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            width=140,
                        ),
                        ft.Container(
                            content=ft.Text(
                                v["pago"],
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            width=110,
                        ),
                        crear_boton(
                            "Editar venta",
                            on_click=lambda e, idx=i: abrir_formulario(idx),
                            secundario=True,
                        ),
                    ],
                ),
            )
            lista_filas.controls.append(fila_ui)

    def ver_estado_dia(e):
        total_bs = 0.0
        total_usd = 0.0
        for v in ventas:
            monto, moneda = parsear_monto_y_moneda(v["pago"])
            if moneda == "USD":
                total_usd += monto
            else:
                total_bs += monto

        texto_resumen = (
            f"Ventas registradas: {len(ventas)}\n"
            f"Recaudación en BS: {total_bs:,.2f} Bs\n"
            f"Recaudación en Dólares: ${total_usd:,.2f}"
        )
        mostrar_alerta("Estado actual del día", texto_resumen)

    def confirmar_actualizar(e):
                def al_confirmar_si(ev):
                        ventas.clear()
                        limpiar_y_cerrar_formulario()
                        renderizar_filas()
                        cerrar_dialogo(dlg_confirmar)
                        page.update()
                        guardar_ventas()

                def al_confirmar_no(ev):
                        cerrar_dialogo(dlg_confirmar)

                dlg_confirmar = ft.AlertDialog(
                        modal=True,
                        title=ft.Text("Confirmar actualización"),
                        content=ft.Text(
                                "¿Estás seguro? Si actualizas, borras la información del día; asegúrate de tomar una captura."
                        ),
                        actions=[
                                ft.TextButton("Sí", on_click=al_confirmar_si),
                                ft.TextButton("No", on_click=al_confirmar_no),
                        ],
                )
                page.show_dialog(dlg_confirmar)

    contenedor_formulario.content = ft.Column(
        spacing=10,
        controls=[
            txt_titulo_form,
            ft.Row(
                wrap=True,
                spacing=10,
                controls=[txt_producto, txt_metodo, txt_pago],
            ),
            ft.Row(
                spacing=10,
                controls=[
                    crear_boton("Finalizar venta", on_click=finalizar_venta),
                    crear_boton("Cancelar", on_click=cancelar_formulario, secundario=True),
                ],
            ),
        ],
    )

    bloque_anadir = ft.Container(
        padding=12,
        border=crear_borde(ft.Colors.OUTLINE),
        border_radius=8,
        content=crear_boton("Añadir venta", on_click=lambda e: abrir_formulario()),
    )

    pie_acciones = ft.Row(
        wrap=True,
        spacing=12,
        controls=[
            crear_boton("Estado actual del día", on_click=ver_estado_dia),
            crear_boton("Actualizar", on_click=confirmar_actualizar, secundario=True),
        ],
    )


    cargar_ventas()
    renderizar_filas()
    page.add(
        ft.Column(
            spacing=14,
            controls=[
                bloque_anadir,
                contenedor_formulario,
                lista_filas,
                pie_acciones,
            ],
        )
    )

   

if __name__ == "__main__":
    ft.run(main)