from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import ValidationError

from operaciones.models import DestinoProvincia, EvidenciaProvincia

from .destinos import validar_imagenes
from .fotos import borrar_foto, subir_foto

CAMPOS_COMUNES = (
    "codigo_orden",
    "fecha",
    "dni",
    "nombres",
    "apellidos",
    "direccion",
    "provincia",
    "departamento",
    "celular",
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
)

CAMPOS_OPERATIVOS = (
    "fecha_recojo_tp",
    "fecha_recojo_usuario",
    "fecha_intercambio_usuario",
    "fecha_entrega",
    "fecha_entrega_tp",
    "peso_1",
    "peso_2",
    "estatus",
    "observaciones",
)

ESTATUS_POR_TIPO = {
    DestinoProvincia.TipoServicio.ENTREGA: {
        DestinoProvincia.Estatus.ENTREGADO,
        DestinoProvincia.Estatus.RECHAZADO,
    },
    DestinoProvincia.TipoServicio.RECOJO: {
        DestinoProvincia.Estatus.RECOGIDO,
        DestinoProvincia.Estatus.RECHAZADO,
    },
    DestinoProvincia.TipoServicio.INTERCAMBIO: {
        DestinoProvincia.Estatus.INTERCAMBIADO,
        DestinoProvincia.Estatus.RECHAZADO,
    },
}


def destinos_provincia_visibles(usuario):
    qs = DestinoProvincia.objects.select_related("cliente").prefetch_related("evidencias")
    rol = getattr(usuario, "rol_nombre", "")
    if rol == "ADMINISTRADOR":
        return qs
    if rol == "CLIENTE":
        return qs.filter(cliente_id=usuario.cliente_id)
    return qs.none()


def _texto_obligatorio(datos, campo):
    valor = str(datos.get(campo) or "").strip()
    if not valor:
        raise ValidationError({campo: ["Este campo es obligatorio."]})
    return valor


def _limpiar_operativos(datos):
    limpio = {campo: None for campo in CAMPOS_OPERATIVOS if campo not in {"estatus", "observaciones"}}
    limpio["estatus"] = ""
    limpio["observaciones"] = ""
    limpio.update({k: v for k, v in datos.items() if k in CAMPOS_OPERATIVOS})
    return limpio


def _campos_ajenos(tipo):
    if tipo == DestinoProvincia.TipoServicio.ENTREGA:
        return ("fecha_recojo_usuario", "fecha_intercambio_usuario", "fecha_entrega_tp", "peso_2")
    if tipo == DestinoProvincia.TipoServicio.RECOJO:
        return ("fecha_recojo_tp", "fecha_intercambio_usuario", "fecha_entrega", "peso_2")
    return ("fecha_recojo_usuario", "fecha_entrega")


def _validar_operativos(tipo, datos):
    estatus = str(datos.get("estatus") or "").strip()
    if estatus and estatus not in ESTATUS_POR_TIPO[tipo]:
        permitidos = ", ".join(sorted(ESTATUS_POR_TIPO[tipo]))
        raise ValidationError({"estatus": [f"Para {tipo} use: {permitidos}."]})

    for campo in _campos_ajenos(tipo):
        datos[campo] = None

    datos["estatus"] = estatus
    datos["observaciones"] = str(datos.get("observaciones") or "").strip()
    return datos


def preparar_destino_provincia(datos):
    preparado = {}
    for campo in ("codigo_orden", "dni", "nombres", "apellidos", "direccion", "provincia", "departamento", "celular"):
        preparado[campo] = _texto_obligatorio(datos, campo)
    preparado["descripcion"] = _texto_obligatorio(datos, "descripcion")
    if "fecha" not in datos or datos["fecha"] is None:
        raise ValidationError({"fecha": ["Este campo es obligatorio."]})
    preparado["fecha"] = datos["fecha"]

    tipo = datos.get("tipo_servicio")
    if tipo not in DestinoProvincia.TipoServicio.values:
        raise ValidationError({"tipo_servicio": ["Use ENTREGA, RECOJO o INTERCAMBIO."]})
    modalidad = datos.get("modalidad")
    if modalidad not in DestinoProvincia.Modalidad.values:
        raise ValidationError({"modalidad": ["Use REGULAR o EXPRESS."]})
    zona = datos.get("zona")
    if zona not in DestinoProvincia.Zona.values:
        raise ValidationError({"zona": ["Use RURAL o URBANO."]})

    campana = str(datos.get("campana") or "").strip()
    if len(campana) > 255:
        raise ValidationError({"campana": ["La campaña no puede superar 255 caracteres."]})

    preparado["tipo_servicio"] = tipo
    preparado["modalidad"] = modalidad
    preparado["zona"] = zona
    preparado["campana"] = campana
    operativos = _limpiar_operativos(datos)
    preparado.update(_validar_operativos(tipo, operativos))
    return preparado


def crear_destino_provincia(*, cliente, datos, usuario):
    if cliente is None or not getattr(cliente, "activo", True):
        raise ValidationError({"cliente_id": ["Indique un cliente activo."]})
    datos = preparar_destino_provincia(datos)
    if DestinoProvincia.objects.filter(cliente=cliente, codigo_orden=datos["codigo_orden"]).exists():
        raise ValidationError({"codigo_orden": ["Ya existe una orden con ese código para el cliente."]})
    return DestinoProvincia.objects.create(cliente=cliente, creado_por=usuario, **datos)


def actualizar_destino_provincia(destino, datos):
    completo = {campo: getattr(destino, campo) for campo in CAMPOS_COMUNES}
    completo.update(datos)
    completo = preparar_destino_provincia(completo)
    if (
        DestinoProvincia.objects.filter(cliente=destino.cliente, codigo_orden=completo["codigo_orden"])
        .exclude(pk=destino.pk)
        .exists()
    ):
        raise ValidationError({"codigo_orden": ["Ya existe una orden con ese código para el cliente."]})
    for campo, valor in completo.items():
        setattr(destino, campo, valor)
    destino.save()
    return destino


def adjuntar_evidencias_provincia(*, destino, fotos, usuario):
    validar_imagenes(fotos, obligatorias=True)
    actuales = destino.evidencias.count()
    if actuales + len(fotos) > settings.FOTOS_MAXIMAS_POR_CIERRE:
        raise ValidationError(
            {"fotos": [f"Puede adjuntar hasta {settings.FOTOS_MAXIMAS_POR_CIERRE} fotos en total."]}
        )
    creadas = []
    with transaction.atomic():
        for foto in fotos:
            creadas.append(
                EvidenciaProvincia.objects.create(
                    destino=destino,
                    subido_por=usuario,
                    archivo=subir_foto(foto, f"provincia/{destino.id}"),
                )
            )
    return creadas


def eliminar_evidencia_provincia(evidencia):
    url = evidencia.archivo
    evidencia.delete()
    borrar_foto(url)
