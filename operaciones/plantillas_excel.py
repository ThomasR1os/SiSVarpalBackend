from datetime import date
from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook


def respuesta_excel(libro, nombre):
    buffer = BytesIO()
    libro.save(buffer)
    respuesta = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return respuesta


def plantilla_destinos():
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Destinos"
    hoja.append(
        [
            "codigo_externo",
            "fecha",
            "tipo_servicio",
            "motivo_servicio",
            "campana",
            "documento_receptor",
            "nombre_receptor",
            "apellido_receptor",
            "telefono_receptor",
            "direccion",
            "distrito",
            "referencia",
            "latitud",
            "longitud",
            "observaciones",
            "codigo_sede",
        ]
    )
    hoy = date.today().isoformat()
    hoja.append(
        [
            "G-001",
            hoy,
            "ENTREGA",
            "Pedido del cliente",
            "Campaña Norte",
            "12345678",
            "Ana",
            "Diaz",
            "999999999",
            "Av. Ejemplo 123",
            "Miraflores",
            "Frente al parque",
            -12.1211,
            -77.0297,
            "",
            "",
        ]
    )
    hoja.append(
        [
            "T-001",
            hoy,
            "TRASLADO",
            "Traslado entre sedes",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "SEDE-01",
        ]
    )
    return respuesta_excel(libro, "plantilla_destinos.xlsx")


def plantilla_destinos_provincia():
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Provincia"
    encabezado = [
        "codigo_orden",
        "fecha",
        "dni",
        "nombres",
        "apellidos",
        "celular",
        "direccion",
        "provincia",
        "departamento",
        "descripcion",
        "campana",
        "tipo_servicio",
        "modalidad",
        "zona",
        "fecha_recojo_tp",
        "fecha_recojo_usuario",
        "fecha_intercambio_usuario",
        "fecha_entrega",
        "fecha_entrega_tp",
        "peso_1",
        "peso_2",
        "estatus",
        "observaciones",
    ]
    hoja.append(encabezado)
    hoy = date.today().isoformat()
    hoja.append(
        [
            "PV-001",
            hoy,
            "12345678",
            "Ana",
            "Diaz",
            "999999999",
            "Jr. Comercio 100",
            "Huancayo",
            "Junín",
            "Entrega de equipo",
            "Campaña Sur",
            "ENTREGA",
            "REGULAR",
            "URBANO",
            "2026-12-10",
            "",
            "",
            hoy,
            "",
            "1.250",
            "",
            "ENTREGADO",
            "",
        ]
    )
    hoja.append(
        [
            "PV-002",
            hoy,
            "87654321",
            "Luis",
            "Perez",
            "988888888",
            "Av. Los Andes 45",
            "Cusco",
            "Cusco",
            "Recojo en tienda",
            "",
            "RECOJO",
            "EXPRESS",
            "URBANO",
            "",
            hoy,
            "",
            "",
            hoy,
            "2.100",
            "",
            "RECOGIDO",
            "Cliente ausente en el primer intento",
        ]
    )
    return respuesta_excel(libro, "plantilla_destinos_provincia.xlsx")


def plantilla_rutas():
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Rutas"
    hoja.append(
        [
            "codigo_ruta",
            "fecha",
            "ruc",
            "placa",
            "documento_conductor",
            "documentos_auxiliares",
            "codigo_base_origen",
            "codigo_base_final",
            "codigo_externo",
            "orden",
        ]
    )
    hoy = date.today().isoformat()
    hoja.append(["R-001", hoy, "20100000001", "ABC123", "87654321", "11223344", "BASE-PRINCIPAL", "BASE-PRINCIPAL", "G-001", 1])
    return respuesta_excel(libro, "plantilla_rutas.xlsx")
